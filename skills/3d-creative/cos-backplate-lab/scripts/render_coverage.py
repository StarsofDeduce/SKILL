# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Make a surface-only Cycles Cryptomatte donor in a fresh Blender background process.
Supported scenes have opaque mesh surfaces or one directly connected Principled BSDF with Alpha per cutout.
Run on the original render file/frame and do not change DOF or any geometry. This file never saves the .blend.
"""
import argparse,bpy,json,sys,math
from pathlib import Path
def configure(samples=256,bounces=32,exclude=()):
    if not bpy.app.background:raise RuntimeError('Use background Blender to keep the source intact.')
    sc=bpy.context.scene
    r=sc.render
    if r.engine!='CYCLES'or r.use_border or r.resolution_percentage!=100:
        raise ValueError('Only full-frame Cycles at 100 percent is supported.')
    if r.use_motion_blur:
        raise ValueError('This still-image worker requires motion blur off on the source.')
    if len(sc.view_layers)!=1 or sc.view_layers[0].material_override:
        raise ValueError('A single View Layer without material override is required.')
    if not (1<=samples<=8192 and 1<=bounces<=1024):raise ValueError('Check samples and bounces.')
    if sc.camera is None:raise ValueError('No active camera.')
    vl=sc.view_layers[0]
    if not vl.use_pass_cryptomatte_object or not vl.use_pass_cryptomatte_material:
        raise ValueError('Enable object and material Cryptomatte for the source render first.')
    for name in exclude:
        if not sc.objects.get(name):raise ValueError('Missing volume object '+name)
    def active_output(mt):
        if not mt or not mt.node_tree:return None
        return next((n for n in mt.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
    if bpy.data.libraries:raise ValueError('Use a self-contained scene without linked libraries.')
    alpha_names=[];surfaces=set();masked=[];mesh_count=0
    for ob in sc.objects:
        if ob.type in ('LIGHT','VOLUME'):
            ob.hide_render=True
            if ob.type=='VOLUME':masked.append(ob.name)
            continue
        if ob.hide_render:continue
        if ob.type in ('CAMERA','EMPTY','ARMATURE','LATTICE','SPEAKER'):
            if ob.instance_collection:raise ValueError('Collection instancing needs a dedicated check.')
            continue
        if ob.type!='MESH' or ob.is_holdout or any(m.type in ('NODES','PARTICLE_SYSTEM','FLUID')for m in ob.modifiers):
            raise ValueError('Review explicitly before coverage render: '+ob.name)
        materials=[sl.material for sl in ob.material_slots if sl.material]
        sockets=[active_output(mt) for mt in materials]
        if ob.name in exclude:
            if not sockets or any(n is None or n.inputs['Surface'].is_linked or not n.inputs['Volume'].is_linked for n in sockets):
                raise ValueError('Only pure volume regions may be excluded: '+ob.name)
            masked.append(ob.name);ob.hide_render=True;continue
        mesh_count+=1
        for mt,n in zip(materials,sockets):
            if n and n.inputs['Volume'].is_linked:raise ValueError('Specify pure volume meshes with --volume-object or handle mixed surfaces individually: '+ob.name)
            if n and n.inputs['Displacement'].is_linked:raise ValueError('Do not bypass shader displacement: '+mt.name)
            surfaces.add(mt)
    for mt in sorted(surfaces,key=lambda a:a.name):
        n=active_output(mt)
        if not n or not n.inputs['Surface'].is_linked:raise ValueError('Review this material manually: '+mt.name)
        nt=mt.node_tree
        for nd in nt.nodes:
            if nd.type in ('GROUP','BSDF_TRANSPARENT','HOLDOUT','BSDF_RAY_PORTAL'):
                raise ValueError('Unsupported shader group, transmission cutout or holdout: '+mt.name)
        leaves=[node for node in nt.nodes if node.type=='BSDF_PRINCIPLED'and (node.inputs['Alpha'].is_linked or node.inputs['Alpha'].default_value<.99999)]
        if leaves and (len(leaves)!=1 or n.inputs['Surface'].links[0].from_node!=leaves[0]):
            raise ValueError('Expected a direct single Principled Alpha: '+mt.name)
        emit=nt.nodes.new('ShaderNodeEmission')
        emit.inputs['Color'].default_value=(1.,1.,1.,1.)
        out=emit.outputs[0]
        if leaves:
            alpha=leaves[0].inputs['Alpha']
            transparent=nt.nodes.new('ShaderNodeBsdfTransparent')
            mix=nt.nodes.new('ShaderNodeMixShader')
            if alpha.is_linked:nt.links.new(alpha.links[0].from_socket,mix.inputs[0])
            else:mix.inputs[0].default_value=alpha.default_value
            nt.links.new(transparent.outputs[0],mix.inputs[1])
            nt.links.new(out,mix.inputs[2]);out=mix.outputs[0]
            alpha_names.append(mt.name)
        nt.links.new(out,n.inputs['Surface'])
    sky=bpy.data.worlds.new('Surface coverage')
    sky.color=(0.,0.,0.)
    sc.world=sky
    r.film_transparent=True
    r.use_compositing=False
    cy=sc.cycles
    cy.use_denoising=False
    cy.use_adaptive_sampling=False
    cy.samples=samples
    cy.max_bounces=cy.diffuse_bounces=cy.glossy_bounces=cy.transmission_bounces=cy.volume_bounces=0
    cy.transparent_max_bounces=bounces
    cy.min_transparent_bounces=bounces
    if hasattr(cy,'use_pass_accurate_cryptomatte'):cy.use_pass_accurate_cryptomatte=True
    bpy.context.view_layer.update()
    cam=sc.camera
    return dict(file=Path(bpy.data.filepath).name,camera=cam.name,frame=sc.frame_current,meshes=mesh_count,alpha=alpha_names,
                excluded_volumes=masked,cryptomatte_depth=vl.pass_cryptomatte_depth,samples=cy.samples,
                min_transparent=cy.min_transparent_bounces,max_transparent=cy.transparent_max_bounces,texture_limit=cy.texture_limit_render,
                dimensions=[r.resolution_x,r.resolution_y],matrix=[list(v)for v in cam.matrix_world],fstop=cam.data.dof.aperture_fstop,
                lens=cam.data.lens,dof=cam.data.dof.use_dof,focus_distance=cam.data.dof.focus_distance)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    ap.add_argument('--frame',type=int)
    ap.add_argument('--volume-object',default=[],action='append')
    ap.add_argument('--samples',default=256,type=int)
    ap.add_argument('--bounces',default=32,type=int)
    ap.add_argument('--backend',choices=['CPU','OPTIX','CUDA','METAL','HIP','ONEAPI'])
    if '--' not in sys.argv or not bpy.app.background:raise RuntimeError('Use background Blender with -- and arguments.')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=args.output.resolve();meta=out.with_suffix('.json')
    if out.suffix.lower()!='.exr' or out.exists() or meta.exists():raise FileExistsError('Choose a fresh EXR and JSON filename.')
    sc=bpy.context.scene
    if args.frame is not None:sc.frame_set(args.frame)
    if args.backend:
        sc.cycles.device='CPU'
        if args.backend!='CPU':
            prefs=bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type=args.backend;prefs.refresh_devices()
            for d in prefs.devices:d.use=d.type==args.backend
            if not any(d.use for d in prefs.devices):raise ValueError('No enabled hardware for that backend.')
            sc.cycles.device='GPU'
    v1=configure(args.samples,args.bounces,args.volume_object)
    out.parent.mkdir(exist_ok=True,parents=True)
    r=sc.render;r.filepath=str(out);r.use_file_extension=True
    v0=r.image_settings
    if hasattr(v0,'media_type'):v0.media_type='MULTI_LAYER_IMAGE'
    v0.file_format='OPEN_EXR_MULTILAYER'
    v0.color_depth='32';v0.exr_codec='ZIP'
    bpy.ops.render.render(write_still=True)
    if not out.is_file()or out.stat().st_size<1024:raise RuntimeError("Rendering the donor failed.")
    with meta.open('x',encoding='utf8')as file:json.dump(v1,file,ensure_ascii=False,indent=2)
    print('Coverage rendered',out,v1['alpha'],len(v1['excluded_volumes']),flush=True)
if __name__=='__main__':main()
