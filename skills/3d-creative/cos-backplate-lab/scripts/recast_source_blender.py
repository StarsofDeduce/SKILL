# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Blender-side hit test invoked by recast_mesh.py with a JSON exchange file."""
from pathlib import Path
import math
import sys


def probe_blender(require, load, save):
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    require(bpy.app.background and '--' in sys.argv,'Run from background Blender only')
    src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
    job=load(src)
    sc=bpy.context.scene
    sc.frame_set(int(job.get('frame',sc.frame_current)))
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    factor=sc.unit_settings.scale_length
    require(factor>0 and sc.camera,'No unit or active camera')
    a=sc.camera.evaluated_get(dg)
    c=a.data;r=sc.render;w,h=r.resolution_x,r.resolution_y
    require(c.type=='PERSP' and w>=h and c.sensor_fit!='VERTICAL' and c.shift_x==c.shift_y==0,'Need an unshifted horizontal perspective camera')
    require(r.resolution_percentage==100 and not r.use_border and abs(r.pixel_aspect_x-r.pixel_aspect_y)<1e-6,'Need square pixels, full frame, 100 percent')
    pos=a.matrix_world.translation
    rot=a.matrix_world.to_3x3().normalized()
    require(abs(rot.determinant()-1)<1.e-6,'Remove camera shear or mirrored parent')
    def swap(q):return [float(q.y),float(q.x),float(q.z)]
    cam=dict(position_m=swap(pos*factor),right=swap(rot.col[0]),up=swap(rot.col[1]),forward=swap(-rot.col[2]),sensor_mm=c.sensor_width,focal_mm=c.lens,size=[w,h])
    require(2<=len(job['points'])<=2048,'Provide 2 to 2048 probes')
    tests=[]
    for i,row in enumerate(job['points']):
        x,y=row['px']
        require(0<=x<w and 0<=y<h,'Use pixel centres within the image')
        name=row['object']
        obj=sc.objects[name].evaluated_get(dg)
        require(obj.type=='MESH' and abs(obj.matrix_world.to_3x3().determinant())>1e-15,name+' must be a nonsingular mesh')
        inv=obj.matrix_world.inverted()
        f=c.lens*w/c.sensor_width
        world_ray=(rot@Vector(((x-w/2)/f,(h/2-y)/f,-1.))).normalized()
        ray=swap(world_ray)
        d=inv.to_3x3()@world_ray
        hit,p,normal,face=obj.ray_cast(inv@pos,d.normalized(),depsgraph=dg)
        require(hit,('Blender missed',name,x,y))
        world=obj.matrix_world@p
        v=world_to_camera_view(sc,a,world)
        require(v.z>0 and math.dist([v.x*w,(1-v.y)*h],[x,y])<.1,('Blender lens or surface mismatch',name))
        tests.append(dict(index=i,object=name,ue_label=row.get('ue_label',name),px=[x,y],point_m=swap(world*factor),ray=ray,face=face))
    save(out,dict(frame=sc.frame_current,blender=bpy.app.version_string,source=bpy.path.basename(bpy.data.filepath),camera=cam,points=tests))
    print('Recast samples',len(tests),flush=True)
