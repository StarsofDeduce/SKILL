# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Blender 5.x. Measure a perspective shot from a saved file without saving it."""
import bpy,math,sys,json
from pathlib import Path
from mathutils import Vector
from collections import Counter
from bpy_extras.object_utils import world_to_camera_view
sc=bpy.context.scene
dest=Path(sys.argv[sys.argv.index('--')+1])
if dest.exists():raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
cam=sc.camera
if not cam or cam.data.type!='PERSP':raise ValueError('Select a perspective camera first')
view=cam.matrix_world.normalized().inverted()
r=sc.render
w=r.resolution_x*r.resolution_percentage*.01
h=r.resolution_y*r.resolution_percentage*.01
unit=sc.unit_settings.scale_length
cd=cam.data
f=cd.view_frame(scene=sc)
hfov=2*math.atan(abs((f[0].x-f[2].x)*.5/f[0].z))
focus=cd.dof.focus_object
fd=abs((view@focus.matrix_world.translation).z) if focus else cd.dof.focus_distance
def rnd(x):return round(float(x),5)
def project(o):
 corners=[o.matrix_world@Vector(p) for p in o.bound_box]
 screen=[world_to_camera_view(sc,cam,p) for p in corners]
 far=max(i.z for i in screen);near=min(i.z for i in screen)
 if far<cd.clip_start or near>cd.clip_end:return
 x=[p.x for p in screen if p.z>0]
 y=[1-p.y for p in screen if p.z>0]
 if not x:return
 if near<=0:b=[0,0,1,1]
 else:b=[max(0,min(x)),max(0,min(y)),min(1,max(x)),min(1,max(y))]
 if b[2]<=b[0] or b[3]<=b[1]:return
 return list(map(rnd,b)),rnd(unit*near),rnd(unit*far),rnd((b[2]-b[0])*w),rnd((b[3]-b[1])*h)
def walk(lc):
 if lc.exclude or lc.collection.hide_render:return
 for o in lc.collection.objects:yield o.name
 for c in lc.children:yield from walk(c)
eligible=set()
for vl in sc.view_layers:
 if vl.use:eligible.update(walk(vl.layer_collection))
objects=[];lights=[]
for ob in sc.objects:
 if ob.hide_render or ob.name not in eligible:continue
 if ob.type=='LIGHT':
  d=ob.data
  lights.append(dict(name=ob.name,kind=d.type,energy=rnd(d.energy),color=list(map(rnd,d.color)),origin=list(map(rnd,ob.matrix_world.translation)),aim=list(map(rnd,ob.matrix_world.to_quaternion()@Vector((0,0,-1)))),linked_to=ob.light_linking.receiver_collection.name if getattr(ob,'light_linking',None) and ob.light_linking.receiver_collection else None))
 if ob.type not in ('MESH','CURVE','VOLUME','FONT') or not ob.visible_camera:continue
 p=project(ob)
 if not p:continue
 b,z0,z1,px,py=p
 objects.append(dict(name=ob.name,kind=ob.type,mesh=ob.data.name,collections=[c.name for c in ob.users_collection],box=b,near_m=z0,far_m=z1,width_px=px,height_px=py,area_pct=rnd(100*px*py/(w*h)),materials=[s.material.name for s in ob.material_slots if s.material],fx=[m.type for m in ob.modifiers if m.show_render]))
meshes={o.data.as_pointer():o.data for o in sc.objects if o.type=='MESH'}
mats={m for o in sc.objects for m in (s.material for s in o.material_slots) if m}
counts=Counter()
def inspect(t,seen):
 if t is None or t.as_pointer() in seen:return
 seen.add(t.as_pointer())
 for n in t.nodes:
  yield n
  if n.type=='GROUP':yield from inspect(n.node_tree,seen)
for m in mats:
 counts.update(set(n.type for n in inspect(m.node_tree,set())))
data=dict(source=bpy.data.filepath,frame=sc.frame_current,cam=cam.name,mm=rnd(cd.lens),horizontal_span_deg_approx=rnd(math.degrees(hfov)),dof=cd.dof.use_dof,focus_axis_m=rnd(fd*unit),focus_object=focus.name if focus else None,fstop=rnd(cd.dof.aperture_fstop),focus_plane_width_m=rnd(2*math.tan(hfov/2)*fd*unit),res=[int(w),int(h)],pixel_aspect=[r.pixel_aspect_x,r.pixel_aspect_y],meshes_unique=len(meshes),faces_unique=sum(len(m.polygons) for m in meshes.values()),materials=len(mats),material_node_presence=dict(counts),light_types=dict(Counter(l['kind'] for l in lights)),lights=lights,objects=sorted(objects,key=lambda o:-o["area_pct"]),scope='Source bounds intersecting the frame. Occlusion, holdout, generated instances and indirect visibility are not resolved. Width at focus assumes a plane perpendicular to the optical axis.')
dest.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
print('SHOT_OK',dest,fd,len(objects),len(lights))
