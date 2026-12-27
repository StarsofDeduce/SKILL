# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Internal worker for gpu_render.py. Only run in a disposable Blender process."""
import json
import os
from pathlib import Path
import runpy
import sys
import traceback

sys.dont_write_bytecode=True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
HELPERS = {'ball':'photo_rig.py', 'light':'probe_series.py', 'coverage':'render_coverage.py'}


def require(value, why):
    if not value:
        raise ValueError(why)


def configure_cache(bpy):
    cache = os.environ.get('COS_BLENDER_CACHE')
    if not cache:
        return
    for attr, folder in [('temporary_directory','Temp'), ('texture_directory','Textures'),
                         ('render_output_directory','Output')]:
        prefs = bpy.context.preferences.filepaths
        if hasattr(prefs, attr):
            path = Path(cache) / folder
            path.mkdir(parents=True, exist_ok=True)
            setattr(prefs, attr, str(path) + os.sep)


def supported(prefs, bpy):
    try:
        return [name for name, *_ in prefs.get_device_types(bpy.context)
                if name in ('OPTIX','CUDA','HIP','ONEAPI','METAL')]
    except (AttributeError, RuntimeError, TypeError):
        # A build without the enum helper can still query each backend in isolation.
        return ['OPTIX','CUDA','HIP','ONEAPI','METAL']


def enumerate_gpu(prefs, backend):
    prefs.compute_device_type = backend
    require(prefs.compute_device_type == backend, 'Backend not available')
    # Query only this backend. Do not use a collection left behind by another
    # backend or hold RNA pointers across a collection resize.
    info = {}
    if hasattr(prefs,'get_device_list'):
        raw = prefs.get_device_list(backend)
        for row in raw:
            if len(row) > 4 and row[1] == backend and type(row[4]) is bool:
                info[row[2]] = row[4]  # Cycles DeviceInfo.use_hardware_raytracing
        try:
            devices = prefs.get_devices_for_type(backend, raw)
        except TypeError:
            devices = prefs.get_devices_for_type(backend)
    elif hasattr(prefs,'get_devices_for_type'):
        devices = prefs.get_devices_for_type(backend)
    else:
        prefs.refresh_devices()
        devices = prefs.devices
    found = []
    for dev in devices:
        if dev.type != backend or not dev.id:
            continue
        # This bit is a hint for routing only. The render log is authoritative.
        found.append(dict(name=dev.name, backend=backend, id=dev.id,
                          rt_hint=info.get(dev.id), optimized=getattr(dev,'is_optimized',None),
                          driver_ok=getattr(dev,'meets_driver_requirement',None)))
    return found


def select(bpy, prefs, request):
    scene = bpy.context.scene
    backend, rt = request['backend'], request['rt']
    if backend == 'CPU':
        scene.cycles.device = 'CPU'
        if getattr(scene.cycles,'use_denoising',False):
            if hasattr(scene.cycles,'denoising_use_gpu'):
                scene.cycles.denoising_use_gpu=False
            if getattr(scene.cycles,'denoiser','')=='OPTIX':
                scene.cycles.denoiser='OPENIMAGEDENOISE'
        require(scene.cycles.device == 'CPU','CPU unavailable')
        return 'CPU'
    entries = enumerate_gpu(prefs, backend)
    matching = [row for row in entries if row['id']==request['id']]
    require(len(matching)==1 and matching[0]['driver_ok'] is not False, 'Selected device or driver unavailable')
    # No hybrid rendering. OptiX and CUDA can refer to the same physical card.
    for d in prefs.devices:
        d.use = d.type==backend and d.id==request['id']
    require([d.id for d in prefs.devices if d.use]==[request['id']], 'Could not isolate the requested GPU')
    if backend=='HIP' and hasattr(prefs,'use_hiprt'):
        prefs.use_hiprt = rt
    if backend=='ONEAPI' and hasattr(prefs,'use_oneapirt'):
        prefs.use_oneapirt = rt
    if backend=='METAL' and hasattr(prefs,'metalrt'):
        try:
            prefs.metalrt = 'ON' if rt else 'OFF'
        except TypeError:
            prefs.metalrt = rt
    if backend not in ('OPTIX','CUDA') and getattr(scene.cycles,'denoiser','')=='OPTIX':
        scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.device = 'GPU'
    require(scene.cycles.device == 'GPU' and prefs.compute_device_type==backend, 'GPU selection failed')
    return matching[0]['name']


def probe_scene(bpy):
    """Ray paths for occlusion, reflection and refraction. No external files."""
    from mathutils import Vector
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 256,144,100
    sc.cycles.samples=8
    sc.cycles.max_bounces=8
    sc.cycles.use_denoising=False
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.seed=19
    sc.render.threads_mode='FIXED'
    sc.render.threads=min(os.cpu_count() or 2,8)
    for ob in list(sc.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    def aim(obj,point):
        obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
    def material(name, color, rough, metal=0, glass=0):
        m=bpy.data.materials.new(name)
        if m.node_tree is None:
            m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        for key,value in [('Base Color',(*color,1)),('Roughness',rough),('Metallic',metal),
                          ('Transmission Weight',glass),('IOR',1.48)]:
            p.inputs[key].default_value=value
        return m
    bpy.ops.object.camera_add(location=(3.35,-10.9,3.7))
    sc.camera=bpy.context.object
    sc.camera.data.lens=60
    aim(sc.camera,(0,0,.84))
    bpy.ops.mesh.primitive_plane_add(size=200)
    floor=material('Slate',(.068,.084,.12),.25)
    bpy.context.object.data.materials.append(floor)
    for x,y,r,mat in [(-1.74,.56,.80,material('Porcelain',(.68,.7,.76),.29)),
                    (.00,.12,.90,material('Brass',(.88,.48,.18),.16,1)),
                    (1.69,-.08,.66,material('Glass',(.59,.9,1),.065,0,1))]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=r,location=(x,y,r))
        obj=bpy.context.object
        obj.data.materials.append(mat)
        for face in obj.data.polygons:
            face.use_smooth=True
    for loc,power,size,color in [((-3,-3,5),630,3.0,(1,.78,.58)), ((2,3,4),810,2.5,(.44,.7,1))]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        obj=bpy.context.object
        obj.data.energy=power
        obj.data.shape='RECTANGLE'
        obj.data.size=size
        obj.data.size_y=.85
        obj.data.color=color
        aim(obj,(0,0,.8))
    sc.world=bpy.data.worlds.new('Studio')
    sc.world.color=(.10,.14,.21)


def mute_extra_outputs(scene):
    # File Output nodes can otherwise write to paths embedded in the source.
    seen=set()
    def visit(tree):
        if not tree or tree.as_pointer() in seen:
            return
        seen.add(tree.as_pointer())
        for node in tree.nodes:
            if node.type=='OUTPUT_FILE':
                node.mute=True
                require(node.mute, 'File Output nodes cannot be muted')
            elif node.type=='GROUP':
                visit(node.node_tree)
    visit(getattr(scene,'compositing_node_group',None) or getattr(scene,'node_tree',None))


def save_still(bpy, cfg, folder):
    sc = bpy.context.scene
    r = sc.render
    require(sc.camera is not None, 'Missing active camera')
    require(not r.use_multiview and not r.use_border,'A single, full camera gate is required')
    if getattr(sc.cycles,'shading_system',False) and cfg['backend'] not in ('CPU','OPTIX'):
        raise RuntimeError('OSL requires a compatible device')
    if cfg.get('samples'):
        sc.cycles.samples=cfg['samples']
    if cfg.get('percent'):
        r.resolution_percentage=cfg['percent']
    fmt = cfg.get('format','png')
    settings=r.image_settings
    if hasattr(settings,'media_type'):
        settings.media_type = 'MULTI_LAYER_IMAGE' if fmt=='multilayer' else 'IMAGE'
    settings.file_format={'png':'PNG','exr':'OPEN_EXR','multilayer':'OPEN_EXR_MULTILAYER'}[fmt]
    settings.color_depth = '16' if fmt=='png' else '32'
    if fmt != 'multilayer':
        settings.color_mode='RGBA' if r.film_transparent else 'RGB'
    if fmt!='png':
        settings.exr_codec='ZIP'
    if hasattr(r,'use_stamp'):
        r.use_stamp=False
    path = folder/('frame.png' if fmt=='png' else 'frame.exr')
    require(not path.exists(), 'Output exists')
    r.use_file_extension=True
    r.filepath=str(path)
    if fmt=='png':
        from blender_print import render_png
        render_png(bpy,sc,path)
    else:
        require('FINISHED' in bpy.ops.render.render(write_still=True), 'Cycles render failed')
    require(path.is_file() and path.stat().st_size>96, 'No final image')
    return path


def run(bpy, payload):
    require(bpy.app.background, 'Requires a fresh background process')
    configure_cache(bpy)
    prefs=bpy.context.preferences.addons['cycles'].preferences
    task=payload['action']
    if task=='types':
        return dict(types=supported(prefs,bpy))
    if task=='list':
        return dict(devices=enumerate_gpu(prefs,payload['backend']))
    folder=Path(payload['folder']).resolve()
    require(folder.is_dir() and not any(folder.iterdir()), 'Fresh output directory required')
    sc=bpy.context.scene
    if task=='probe':
        probe_scene(bpy)
    else:
        require(bpy.data.filepath and Path(bpy.data.filepath).samefile(payload['scene']), 'Source scene not loaded')
        for layer_scene in bpy.data.scenes:
            mute_extra_outputs(layer_scene)
        if payload.get('frame') is not None:
            sc.frame_set(payload['frame'])
    original_engine=sc.render.engine
    if task in ('still','tiles'):
        sc.render.engine='CYCLES'
        if sc.render.use_sequencer and sc.sequence_editor and len(sc.sequence_editor.strips):
            raise ValueError('Disable the sequencer in a render copy to use a scene camera')
    require(sc.render.engine=='CYCLES','Use a Cycles scene for auxiliary passes')
    name=select(bpy,prefs,payload)
    if payload['backend']!='CPU' and getattr(sc.cycles,'use_guiding',False):
        raise RuntimeError('Path guiding requires a CPU device; keep the project settings')
    if task in ('still','tiles'):
        import detail_capture
        if task=='still':detail_capture.recheck(bpy,payload)
    print('COS_CYCLES_BEGIN',flush=True)
    if task=='tiles':
        path=detail_capture.shoot(bpy,payload,folder)
    elif task in ('probe','still'):
        path=save_still(bpy,payload,folder)
    else:
        file=HERE/HELPERS[task]
        path=folder/({'ball':'ball.png','light':'series','coverage':'coverage.exr'}[task])
        args=payload['args']
        require(not any(a.startswith('--backend') or a=='--' for a in args), 'Select backend with gpu_render.py')
        sys.argv=[str(file),'--',str(path),*args]
        runpy.run_path(str(file),run_name='__main__')
        if task=='light':
            path=path/'series.json'
        require(path.is_file(),'Auxiliary job failed')
    print('COS_CYCLES_END',flush=True)
    return dict(name=name, backend=payload['backend'], device=sc.cycles.device,
                samples=sc.cycles.samples, engine=sc.render.engine, original_engine=original_engine,
                frame=sc.frame_current, image=path.relative_to(folder).as_posix(),
                denoiser=getattr(sc.cycles,'denoiser','') if sc.cycles.use_denoising else None)


if __name__=='__main__':
    import bpy
    ticket=Path(sys.argv[sys.argv.index('--')+1])
    req=json.loads(ticket.read_text('utf-8'))
    result={'blender':bpy.app.version_string}
    try:
        result.update(run(bpy,req))
        result['ok']=True
    except BaseException as error:
        result.update(ok=False,error=str(error) or type(error).__name__)
        traceback.print_exc()
    with ticket.with_suffix('.result.json').open('x', encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False)
    if not result['ok']:
        raise RuntimeError('Cycles worker did not finish')
