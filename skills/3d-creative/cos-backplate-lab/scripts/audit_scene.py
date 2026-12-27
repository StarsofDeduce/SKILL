# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Read-only Blender audit. Run with --disable-autoexec, one file per process."""
import bpy,sys,json,os,math
from pathlib import Path
from collections import Counter
sc=bpy.context.scene
dest=Path(sys.argv[sys.argv.index('--')+1])
if dest.exists(): raise FileExistsError(dest)
dest.parent.mkdir(parents=True,exist_ok=True)
def hist(seq):
 return dict(Counter(seq).most_common())
def vec(v):return [round(x,5) for x in v]
def nodes(tree,visited):
 if not tree or tree.as_pointer() in visited:return
 visited.add(tree.as_pointer())
 for n in tree.nodes:
  yield n
  if n.type=='GROUP':yield from nodes(n.node_tree,visited)
def filepath(item):
 try:return bpy.path.abspath(item.filepath,library=item.library)
 except Exception:return ''
def info(im):
 f=filepath(im); v0=bool(im.packed_file or im.packed_files)
 v1='packed' if v0 else 'virtual' if im.source in ['GENERATED','VIEWER'] else 'pattern' if im.source in ['TILED','SEQUENCE'] else 'present' if os.path.isfile(f) else 'missing'
 return dict(name=im.name,path=f,source=im.source,status=v1,users=im.users,space='' if im.source=='VIEWER' else im.colorspace_settings.name)
def camera(c):
 d=c.data
 return dict(name=c.name,type=d.type,position=vec(c.matrix_world.translation),lens=d.lens,sensor=d.sensor_width,shift=[d.shift_x,d.shift_y],rotation_deg=vec(map(math.degrees,c.matrix_world.to_euler())),focus=d.dof.focus_object.name if d.dof.focus_object else d.dof.focus_distance,fstop=d.dof.aperture_fstop,dof=d.dof.use_dof)
def mat(m):
 ns=list(nodes(m.node_tree,set()))
 return dict(name=m.name,users=m.users,nodes=hist(n.type for n in ns),images=[n.image.name for n in ns if n.type=='TEX_IMAGE' and n.image],inputs=[{i.name:(i.links[0].from_node.type if i.is_linked else round(i.default_value,4)) for i in n.inputs if i.name in ('Metallic','Roughness','IOR','Transmission Weight','Coat Weight')} for n in ns if n.type=='BSDF_PRINCIPLED'][:8])
obs=list(sc.objects)
r=sc.render
cy=sc.cycles
objs=[dict(name=o.name,geo=o.data.name,faces=len(o.data.polygons),verts=len(o.data.vertices),uv=len(o.data.uv_layers),size=vec(o.dimensions),scale=vec(o.scale),location=vec(o.matrix_world.translation),hidden=o.hide_render,collections=[c.name for c in o.users_collection],materials=[m.name if m else '' for m in o.data.materials],mods=[m.type for m in o.modifiers]) for o in obs if o.type=='MESH']
lights=[dict(name=o.name,type=o.data.type,energy=o.data.energy,color=vec(o.data.color),location=vec(o.matrix_world.translation),hidden=o.hide_render) for o in obs if o.type=='LIGHT']
data=dict(blend=bpy.data.filepath,version=bpy.app.version_string,file_version=bpy.data.version,scene=sc.name,frame=sc.frame_current,scale=sc.unit_settings.scale_length,engine=r.engine,res=[r.resolution_x,r.resolution_y,r.resolution_percentage],look=[sc.view_settings.view_transform,sc.view_settings.look,sc.view_settings.exposure],cycles={k:getattr(cy,k,None) for k in ['samples','use_denoising','max_bounces','diffuse_bounces','glossy_bounces','transmission_bounces','volume_bounces','adaptive_threshold']},world=hist(n.type for n in nodes(sc.world.node_tree if sc.world else None,set())),active=sc.camera.name if sc.camera else None,cameras=[camera(c) for c in obs if c.type=='CAMERA'],types=hist(o.type for o in obs),lights=lights,images=[info(im) for im in bpy.data.images],materials=[mat(m) for m in bpy.data.materials if m.users],objects=objs,collections=[c.name for c in bpy.data.collections],libraries=[filepath(x) for x in bpy.data.libraries],volumes=[filepath(x) for x in bpy.data.volumes])
dest.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf-8')
print('AUDIT_OK',dest,len(objs),len(lights),hist(im['status'] for im in data['images']))
