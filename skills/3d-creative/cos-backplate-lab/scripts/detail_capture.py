# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Private Blender worker functions for camera-border proof. Called only by cycles_worker.py."""
import hashlib
import json
import math
from pathlib import Path
import re
import time

import detail_gate as gate
import assembly_scene
from blender_print import render_png

NON_RENDERABLE={'CAMERA','EMPTY','LIGHT','LIGHT_PROBE','SPEAKER','ARMATURE','LATTICE'}


def signature(payload):
    return hashlib.sha256(json.dumps(payload,sort_keys=True,allow_nan=False,ensure_ascii=False,
                                    separators=(',',':')).encode('utf8')).hexdigest()


def dependencies(bpy):
    """Read current linked dependencies from the host, never from an untrusted checklist."""
    files=set()
    for data_name in ('images','volumes','libraries','movieclips','fonts','cache_files','sounds'):
        for entry in getattr(bpy.data,data_name,[]):
            raw=getattr(entry,'filepath','')
            if (not raw or raw=='<builtin>' or getattr(entry,'packed_file',None)
                    or getattr(entry,'packed_files',None)
                    or getattr(entry,'source','') in ('GENERATED','VIEWER')):
                continue
            names=[raw]
            if '<UDIM>' in raw and getattr(entry,'tiles',None):
                names=[raw.replace('<UDIM>',str(tile.number)) for tile in entry.tiles]
            for name in names:
                f=Path(bpy.path.abspath(name,library=entry.library)).resolve()
                gate.require(f.is_file(),'Missing external asset. Check or pack the file: '+entry.name)
                files.add(f)
                if getattr(entry,'source','')=='SEQUENCE' or getattr(entry,'is_sequence',False):
                    m=re.fullmatch(r'(.*?)(\d+)(\.[^.]+)',f.name)
                    if m:
                        rx=re.compile(re.escape(m[1])+r'\d{'+str(len(m[2]))+r'}'+re.escape(m[3]),re.I)
                        files.update(v for v in f.parent.iterdir() if v.is_file() and rx.fullmatch(v.name))
    contents=sorted([gate.hashfile(f) for f in files])
    return dict(count=len(contents),sha256=signature(contents))


def camera(scene):
    cam=scene.camera
    r=scene.render
    c=scene.cycles
    return dict(camera=cam.name,world_matrix=[list(v)for v in cam.matrix_world],frame=scene.frame_current,
                lens=cam.data.lens,focus=cam.data.dof.focus_distance,aperture=cam.data.dof.aperture_fstop,
                dof=cam.data.dof.use_dof,blur=r.use_motion_blur,shift=[cam.data.shift_x,cam.data.shift_y],
                sensor=[cam.data.sensor_width,cam.data.sensor_height],size=[r.resolution_x,r.resolution_y],
                pixel_aspect=[r.pixel_aspect_x,r.pixel_aspect_y],projection=cam.data.type,seed=c.seed,
                exposure=scene.view_settings.exposure,view=scene.view_settings.view_transform,look=scene.view_settings.look)


def projection(obj,mat,matrix,w,h,near):
    # Bounds are deliberately conservative. They do not assert that an object survived occlusion.
    from mathutils import Vector
    box=list(obj.bound_box)
    if not box or all(tuple(v)==(-1.,-1.,-1.) for v in box):
        return None
    points=[matrix@mat@Vector(p).to_4d()for p in box]
    front=[p for p in points if p.w>=near]
    for a in points:
        if a.w>=near:continue
        for b in points:
            if b.w>=near:front.append(a.lerp(b,(near-a.w)/(b.w-a.w)))
    if not front:return None
    xx=[(1+x.x/x.w)*w/2 for x in front]
    yy=[(1-x.y/x.w)*h/2 for x in front]
    rect=[max(0,math.floor(min(xx))),max(0,math.floor(min(yy))),
          min(w,math.ceil(max(xx))),min(h,math.ceil(max(yy)))]
    return rect if rect[0]<rect[2] and rect[1]<rect[3]else None


def inventory(bpy,src,grid):
    scene=bpy.context.scene
    r=scene.render
    w,h=r.resolution_x,r.resolution_y
    deps=bpy.context.evaluated_depsgraph_get()
    cam=scene.camera.evaluated_get(deps)
    gate.require(cam.data.type in ('PERSP','ORTHO'),'Use a perspective or orthographic production camera')
    near=max(1.e-6,cam.data.clip_start) if cam.data.type=='PERSP' else .000001
    matrix=cam.calc_matrix_camera(deps,x=w,y=h,scale_x=r.pixel_aspect_x,scale_y=r.pixel_aspect_y)@cam.matrix_world.normalized().inverted()
    records=[]
    def record(obj,world,source,label,instanced=False):
        raw=obj.original
        name=raw.name_full
        slots=[slot.material.name if slot.material else '' for slot in obj.material_slots]
        box=projection(obj,world,matrix,w,h,near)
        def touches(core):
            if not box:return False
            x,y,a,b=box;l,t,u,v=core
            return max(l,x)<min(a,u) and max(t,y)<min(b,v)
        zones=[item['id'] for item in grid if touches(item['core'])]
        extra=not (box and zones) or raw.hide_render or not raw.visible_camera
        if box and min(box[2]-box[0],box[3]-box[1])<24:extra=True
        count=len(obj.data.polygons) if obj.type=='MESH' else None
        flags=[]
        if not math.isfinite(world.to_3x3().determinant()):flags.append('nonfinite transform')
        group=raw.users_collection[0].name if raw.users_collection else obj.type
        records.append(dict(id=label,name=name,group=group,type=obj.type,
            source=source,mesh=getattr(obj.data,'name',''),polygons=count,materials=slots,
            center=[round(float(x),6)for x in world.translation],transform=signature([list(v)for v in world]),
            rect=box,zones=zones,extra_required=bool(extra),instanced=instanced,blockers=flags))
    for obj in scene.objects:
        if obj.type in NON_RENDERABLE:continue
        e=obj.evaluated_get(deps)
        record(e,e.matrix_world,'包围盒候选区域',obj.name_full)
    # Geometry Nodes and collection instances. A shared mesh is allowed; placement is per instance.
    for row in deps.object_instances:
        if not row.is_instance:continue
        obj=row.object
        if obj.type in NON_RENDERABLE:continue
        parent=row.parent.original.name_full if row.parent else ''
        parts=[v for v in row.persistent_id if v!=2147483647]
        label=' / '.join([parent,obj.original.name_full,'.'.join(str(k)for k in parts)])
        record(obj,row.matrix_world,'实例投影',label,True)
    keys=[v['id'] for v in records]
    gate.require(records and len(set(keys))==len(keys),'No renderable objects or ambiguous occurrence names')
    records.sort(key=lambda q:q['id'])
    return dict(schema='cos-inventory-1',source_sha256=src,size=[w,h],frame=scene.frame_current,
                dependencies=dependencies(bpy),objects=records)


def recheck(bpy,payload):
    """Do not start a full-frame exposure after a file, frame or dependency change."""
    folder=Path(payload['detail'])
    check=gate.admit(folder,Path(payload['scene']),bpy.context.scene.frame_current)
    gate.require(check==payload['receipt'],'Approval record changed during device selection')
    capture=gate.load(folder/'tiles.json')
    expected=gate.load(folder/'subjects.json')
    gate.require(camera(bpy.context.scene)==capture['camera'],'Camera or display settings changed')
    current=inventory(bpy,capture['source_sha256'],capture['rows'])
    assembly_scene.check_before(bpy,Path(payload['scene']),current)
    gate.require(current==expected,'External dependencies, objects or evaluated transforms changed')


def shoot(bpy,cfg,folder):
    scene=bpy.context.scene
    r=scene.render
    gate.require(scene.camera and not r.use_border and not r.use_multiview,
                 'Prepare a single full-gate camera and leave Render Region disabled in the saved copy')
    if r.use_sequencer and scene.sequence_editor:
        strips=getattr(scene.sequence_editor,'strips',getattr(scene.sequence_editor,'sequences',[]))
        gate.require(not len(strips),'Disable sequencer output on the render copy')
    gate.require(r.resolution_percentage==100,'Set the production scene resolution to 100 percent before review')
    w,h=r.resolution_x,r.resolution_y
    pad=cfg.get('padding')
    if pad is None:pad=min(64,max(0,min(w,h)//32))
    grid=gate.grid_for(w,h,pad)
    src=gate.hashfile(Path(cfg['scene']))
    bpy.context.view_layer.update()
    camera_data=camera(scene)
    subjects=inventory(bpy,src,grid)
    assembly_scene.check_before(bpy,Path(cfg['scene']),subjects,folder)
    gate.write(folder/'subjects.json',subjects)
    samples=cfg.get('samples') or min(scene.cycles.samples,160)
    scene.cycles.samples=samples
    if scene.cycles.use_adaptive_sampling:
        scene.cycles.adaptive_min_samples=min(samples,scene.cycles.adaptive_min_samples)
    # Keep production lights, lens, materials, shutter, denoising and compositor intact.
    settings=r.image_settings
    if hasattr(settings,'media_type'):settings.media_type='IMAGE'
    settings.file_format='PNG'
    settings.color_depth='16'
    settings.color_mode='RGBA' if r.film_transparent else 'RGB'
    r.use_border=True;r.use_crop_to_border=True;r.use_file_extension=True
    r.use_stamp=False;r.use_persistent_data=False
    for row in grid:
        key=row['id']
        x,y,a,b=row['rect']
        # Avoid down-rounding at Blender's integer pixel conversion.
        r.border_min_x=(x+.09375)/w;r.border_max_x=min(1.,(a+.09375)/w)
        r.border_min_y=(h-b+.09375)/h;r.border_max_y=min(1.,(h-y+.09375)/h)
        f=folder/(key+'.png')
        gate.require(not f.exists(),'Existing region image')
        r.filepath=str(f)
        print('BORDER',key,'BEGIN',x,y,a,b,flush=True)
        start=time.monotonic()
        render_png(bpy,scene,f)
        gate.require(f.is_file(), 'Failed to render region '+key)
        elapsed=round(time.monotonic()-start,3)
        with f.open('rb')as stream:head=stream.read(26)
        size=[int.from_bytes(head[i:i+4],'big') for i in (16,20)]
        gate.require(size==[a-x,b-y] and head[24]==16,'Unexpected local output size or depth '+key)
        row.update(size=size,file=f.name,bytes=f.stat().st_size,seconds=elapsed,sha256=gate.hashfile(f))
        print('BORDER',key,'END',*size,elapsed,row['sha256'],flush=True)
    gate.require(gate.hashfile(Path(cfg['scene']))==src,'Source changed while collecting the regions')
    gate.require(camera(scene)==camera_data and dependencies(bpy)==subjects['dependencies'],
                 'Camera or dependencies changed during review')
    gate.verify_assembly(subjects,Path(cfg['scene']),archive=False)
    manifest=dict(schema='tile-run-1',source_sha256=src,source_name=Path(cfg['scene']).name,kind='grid4',
      camera=camera_data,padding=pad,samples=samples,rows=grid,engine=scene.render.engine,
      inventory_sha256=gate.hashfile(folder/'subjects.json'),object_count=len(subjects['objects']))
    p=folder/'capture.json'
    gate.write(p,manifest)
    return p
