# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Read a perspective camera and shared landmarks from Blender in a new background process. Never saves the scene.
Input JSON uses {"frames":[1,2],"landmarks_m":[...]} in shared UE-world axes, metres, or {"objects":[...]} naming Blender objects.
Assumes the export mapping (X, Y, Z) in Blender to (Y, X, Z) in UE. Full-frame square pixels only.
"""
import sys,json,math,argparse
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
def check(flag,msg):
 if not flag:raise ValueError(msg)
def swap(q):return [float(q[1]),float(q[0]),float(q[2])]
def capture(sc,cfg,fr):
 sc.frame_set(int(fr))
 bpy.context.view_layer.update()
 dep=bpy.context.evaluated_depsgraph_get()
 src=sc.camera
 check(src and src.data.type=='PERSP','Need the active perspective camera')
 ca=src.evaluated_get(dep)
 m=ca.matrix_world.copy();R=m.to_3x3().normalized()
 chk=R.transposed()@R
 check(R.determinant()>.999 and all(abs(chk[r][c]-float(r==c))<.00001 for r in range(3)for c in range(3)),'Apply camera shear or mirrored parenting before export.')
 unit=sc.unit_settings.scale_length
 rend=sc.render;w,h=rend.resolution_x,rend.resolution_y
 check(unit>0 and w>0 and h>0 and rend.resolution_percentage==100,'Use a valid scene at 100% output size')
 check(not rend.use_border and abs(rend.pixel_aspect_x-rend.pixel_aspect_y)<1.e-6,'Use a full image with square pixels')
 def px(pt):
  f=world_to_camera_view(sc,ca,pt)
  check(f.z>0,'A landmark is behind this camera')
  return [float(f.x*w),float((1.-f.y)*h)]
 center=px(m.translation-R.col[2])
 sx=px(m.translation-R.col[2]+R.col[0])[0]-center[0]
 sy=center[1]-px(m.translation-R.col[2]+R.col[1])[1]
 check(abs(sx/sy-1)<.0001,'Unequal scales, check filmback, crop or large world coordinates')
 # Camera gate is measured in camera space, so world precision cannot shift the optical centre.
 frame=ca.data.view_frame(scene=sc)
 view=[(v.x/(-v.z),v.y/(-v.z))for v in frame]
 left=min(v[0]for v in view);right=max(v[0]for v in view);top=max(v[1]for v in view)
 sensor=ca.data.lens*(right-left)
 reference=[-left/(right-left)*w,top/(right-left)*w]
 check(math.dist(center,reference)<.10,'Camera origin precision too low. Rebase at the camera.')
 cam=dict(size=[w,h],position_m=swap(m.translation*unit),forward=swap(-R.col[2]),up=swap(R.col[1]),right=swap(R.col[0]),focal_mm=ca.data.lens,sensor_mm=sensor,center_px=reference)
 pts=cfg.get('landmarks_m')
 names=cfg.get('objects',[])
 if names:
  check(not pts and len(set(names))==len(names),'Use exactly one kind of landmark with unique names')
  pts=[swap(bpy.data.objects[n].evaluated_get(dep).matrix_world.translation*unit)for n in names]
 check(pts and len(pts)>=3 and all(len(p)==3 and all(math.isfinite(a)for a in p)for p in pts),'Need at least 3 distinct landmarks')
 xy=[px(Vector(swap(p))/unit)for p in pts]
 check(all(0<=x<w and 0<=y<h for x,y in xy),'Use in-frame landmarks')
 return dict(frame=fr,name=src.name,camera=cam,unit_m=unit,objects=names,landmarks_m=pts,pixels_native=xy,aperture=ca.data.dof.aperture_fstop,focus_setting_bu=ca.data.dof.focus_distance,notes='Full perspective projection. Focus distance is the scalar property. If using a focus object, verify that object separately. No compositor lens distortion or warp.')
def main():
 check(bpy.app.background,'Run with -b in a fresh process')
 p=argparse.ArgumentParser();p.add_argument('spec',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
 cfg=json.loads(a.spec.read_text(encoding='utf-8-sig'))
 sc=bpy.context.scene
 v0=[capture(sc,cfg,fr)for fr in cfg.get('frames',[sc.frame_current])]
 with a.out.open('x',encoding='utf8')as f:json.dump(v0,f,ensure_ascii=False,indent=2)
 print('CAMERA_READBACK',len(v0),len(v0[0]['landmarks_m']),a.out)
if __name__=='__main__':main()
