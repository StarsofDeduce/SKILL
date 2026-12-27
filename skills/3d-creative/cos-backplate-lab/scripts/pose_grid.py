# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Blender background only. Project foot and head positions from a real floor mesh without modifying the project."""
import bpy,json,sys,argparse,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output',type=Path)
parser.add_argument('--surface',required=True,help='Name of a mesh to ray cast against')
loc=parser.add_mutually_exclusive_group(required=True)
loc.add_argument('--anchor',help='Name of an existing object with origin at the approximate foot position')
loc.add_argument('--at',type=float,nargs=3,metavar=('X','Y','Z'),help='Approximate foot position in world metres')
parser.add_argument('--radius-cm',type=int,required=True,help='Horizontal half width of sampled line, centimetres')
parser.add_argument('--height-cm',type=int,nargs=2,required=True,metavar=('MIN','MAX'))
parser.add_argument('--reach-m',type=float,default=.35,help='Allow this distance above and below the expected ground surface')
parser.add_argument('--step-cm',type=int,default=1)
if not bpy.app.background or '--' not in sys.argv:raise ValueError('Invoke with Blender in background and use -- before script arguments')
a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
if a.output.exists():raise FileExistsError(a.output)
low,high=a.height_cm
if low<1 or low>high or a.radius_cm<0 or a.step_cm<1 or a.reach_m<=0 or not math.isfinite(a.reach_m):raise ValueError('Check lengths and ranges')
sc=bpy.context.scene
r=sc.render
unit=sc.unit_settings.scale_length
if unit<=0 or r.use_border:raise ValueError('Use a full uncropped frame and positive scale length')
dg=bpy.context.evaluated_depsgraph_get()
cam=sc.camera.evaluated_get(dg) if sc.camera else None
if not cam or cam.data.type not in ('PERSP','ORTHO'):raise ValueError('Need an active perspective or orthographic camera')
obj=sc.objects[a.surface]
if obj.type!='MESH':raise ValueError('Use an evaluated mesh as the surface')
floor=obj.evaluated_get(dg)
world=floor.matrix_world
inverse=world.inverted()
normal_to_world=inverse.to_3x3().transposed()
centre=sc.objects[a.anchor].evaluated_get(dg).matrix_world.translation if a.anchor else Vector(a.at)/unit
if not all(math.isfinite(v) for v in centre):raise ValueError('Position must be finite')
up=Vector((0.,0.,1.))
right=cam.matrix_world.to_3x3()@Vector((1.,0.,0.))
right.z=0
if right.length<1.e-6:raise ValueError('Image horizontal points vertically. Choose a reference direction explicitly in a copy of this script.')
right.normalize()
W=r.resolution_x*r.resolution_percentage//100
H=r.resolution_y*r.resolution_percentage//100
tree=BVHTree.FromObject(obj,dg,epsilon=0.0)
def px(v):
 p=world_to_camera_view(sc,cam,v)
 if p.z<=0:raise ValueError('Position behind camera')
 return [round(p.x*W,3),round((1.-p.y)*H,3)]
def in_frame(pt):return 0<=pt[0]<W and 0<=pt[1]<H
reach=up*(a.reach_m/unit)
samples=[]
errors=[]
for offset in sorted(set(range(-a.radius_cm,a.radius_cm+1,a.step_cm))|{0,a.radius_cm}):
 approximate=centre+right*(offset/100/unit)
 source=inverse@(approximate+reach)
 ray=(inverse@(approximate-reach))-source
 point,normal,face,distance=tree.ray_cast(source,ray.normalized(),ray.length)
 if point is None:
  errors.append({'offset_cm':offset,'issue':'no surface hit within reach'})
  continue
 slope=math.degrees((normal_to_world@normal).normalized().angle(up))
 point=world@point
 foot=px(point)
 heights={str(h):px(point+up*(h/100/unit)) for h in range(low,high+1)}
 outside=[int(h) for h,v in heights.items() if not in_frame(v)]
 samples.append(dict(offset_cm=offset,x=float(point.x*unit),y=float(point.y*unit),z=float(point.z*unit),ground=foot,heights_cm=heights,slope_degrees=round(slope,3),foot_in_frame=in_frame(foot),off_frame_heights=outside))
if not samples:raise ValueError('No hit. Verify origin, evaluated mesh, scene units and reach.')
data=dict(surface=obj.name,camera=cam.name,frame_px=[W,H],frame=sc.frame_current,scale_length_m=unit,unit='World position in metres. Full image pixels are measured from upper left. +Z is up.',limitations='Single mesh, current frame, centre line. Does not test obstructions, shoe size or post-compositing lens effects.',bounds_cm=[-a.radius_cm,a.radius_cm],height_cm=[low,high],step_cm=a.step_cm,reach_m=a.reach_m,samples=samples,missing=errors)
a.output.parent.mkdir(parents=True,exist_ok=True)
with a.output.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
print('Saved',a.output,'hits',len(samples),'missing',len(errors),'on-frame feet',sum(o['foot_in_frame'] for o in samples))
if errors:raise ValueError('Incomplete surface, inspect missing offsets in output')
