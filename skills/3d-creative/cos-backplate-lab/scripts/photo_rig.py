# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Render a selected reference sphere and four neutral cards without saving any changes to the .blend.
Run on a complete perspective still. Coordinates are in world metres with Z up. Native Blender 5.3.
"""
import argparse,json,sys,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector as V, Matrix
from bpy_extras.object_utils import world_to_camera_view

def rig(foot_m,height=1.48,radius=.132,target='diffuse'):
    if target not in ('diffuse','metal','pair'):
        raise ValueError('Select diffuse, metal or pair.')
    if not bpy.app.background:
        raise RuntimeError('Only use in a fresh background process.')
    sc=bpy.context.scene
    camera=sc.camera
    if not camera or camera.data.type!='PERSP':
        raise ValueError('An active perspective camera is required.')
    render=sc.render
    if render.use_border or render.resolution_percentage!=100:
        raise ValueError('Use full frame and 100 percent resolution.')
    if sc.render.engine!='CYCLES':
        raise ValueError('Requires Cycles.')
    unit=sc.unit_settings.scale_length
    if not 0.<unit<=10000. or not all(math.isfinite(v) for v in [*foot_m,height,radius]):
        raise ValueError('Invalid scale or coordinates.')
    if not .025<=radius<=.40 or height<=radius*5.5:
        raise ValueError('Check target height or sphere radius.')
    bpy.context.view_layer.update()
    q=V(foot_m)
    up=V((0,0,1))
    to_eye=camera.matrix_world.translation*unit-q
    to_eye.z=0.
    if to_eye.length<radius*4.:
        raise ValueError('The station must be in front of and away from the camera.')
    front=to_eye.normalized()
    right=up.cross(front)
    group=bpy.data.collections.new('只用于测光 · 灰球与中性卡')
    sc.collection.children.link(group)
    frame=Matrix((right,-front,up)).transposed()
    def loc(x,y,z):
        return q+right*x+front*y+up*z
    def material(name,value,metal=False):
        m=bpy.data.materials.new(name)
        if m.node_tree is None:
            m.use_nodes=True
        nt=m.node_tree
        nt.nodes.clear()
        n=nt.nodes.new('ShaderNodeBsdfPrincipled'if metal else 'ShaderNodeBsdfDiffuse')
        n.inputs['Base Color' if metal else 'Color'].default_value=(value,value,value,1.)
        if metal:n.inputs['Metallic'].default_value=1.
        n.inputs['Roughness'].default_value=.023 if metal else 0.
        output=nt.nodes.new('ShaderNodeOutputMaterial');output.location=(360,0)
        nt.links.new(n.outputs[0],output.inputs['Surface'])
        return m
    def part(name,mt,pos,diameter,ball=False):
        a=bpy.data.meshes.new(name)
        bm=bmesh.new()
        if ball:
            bmesh.ops.create_uvsphere(bm,u_segments=128,v_segments=72,radius=.5)
        else:
            bmesh.ops.create_cube(bm,size=1.)
        bm.to_mesh(a);bm.free();a.update()
        if ball:
            for p in a.polygons:p.use_smooth=True
        o=bpy.data.objects.new(name,a);group.objects.link(o);a.materials.append(mt)
        o.matrix_world=Matrix.Translation(pos/unit)@frame.to_4x4()@Matrix.Diagonal([v/unit for v in diameter]+[1.])
        return o
    def pixel(pt):
        a=world_to_camera_view(sc,camera,pt/unit)
        x=(a.x*render.resolution_x)
        y=((1.-a.y)*render.resolution_y)
        if a.z<=0 or not 0<x<render.resolution_x or not 0<y<render.resolution_y:
            raise ValueError('Reference point not in view. Test full composition first.')
        return [round(float(x),4),round(float(y),4)]
    black=material('卡座 · 消光',.022)
    mt={v:material('中性漫反射 %g'%v,v)for v in (.03,.18,.5,.90)}
    chrome=material('镜面球 · 铝',.914,True)
    r=radius
    def box(label,x,y,z,w,d,h,m=black):
        part(label,m,loc(x,y,z),(w,d,h))
    # Neutral card and target share a single post. Use independent passes by default.
    rail=height-1.32*r
    box('支架',0.,-.34*r,rail*.497,.143*r,.143*r,rail*1.009)
    box('底座',0.,-.34*r,.032*r,1.33*r,1.05*r,.091*r)
    box('横臂',0.,-.17*r,rail,(2.928 if target=='pair' else .51)*r,.484*r,.087*r)
    anchors={};checks=[]
    sunlights=[o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN' and not o.hide_render and o.data.energy>0]
    for side,mt0,label in [(-1,mt[.18],'diffuse'),(1,chrome,'metal')]:
        if target!='pair' and target!=label:continue
        dx=side*1.318*r if target=='pair' else 0.
        centre=loc(dx,0.,height)
        part('灰球' if side<0 else '镜面球',mt0,centre,(r*2.,)*3,True)
        box('支销',dx,0.,rail+.17*r,.098*r,.098*r,.359*r)
        px=pixel(centre)
        for u in (up,right,-up,-right):pixel(centre+u*radius)
        samples={}
        for name,u,v in [('face',0.,0.),('sky',0.,.74),('floor',0.,-.74),('left',-.73,0.),('right',.73,0.),('upper_right',.64,.51)]:
            n=front*math.sqrt(1-u*u-v*v)+right*u+up*v
            pt=centre+n*r
            samples[name]=pixel(pt)
            if label=='diffuse':
                for lamp in sunlights:
                    sun=(lamp.matrix_world.to_3x3()@up).normalized()
                    delta=loc(1.318*r,0.,height)-pt
                    cosine=n.dot(sun)
                    along=delta.dot(sun)
                    perp=delta.cross(sun).length
                    occluded=(target=='pair' and cosine>0 and along>0 and perp<r)
                    checks.append(dict(sun=lamp.name,patch=name,dot=round(float(cosine),6),
                        would_face_sun=bool(cosine>0),ray_distance_to_metal_centre_m=round(float(perp),7) if target=='pair' else None,
                        blocked_by_metal_on_central_sun_ray=bool(occluded)))
        anchors[label]=dict(centre=px,world_m=list(centre),samples=samples)
    card_z=height-2.572*r
    box('中性卡背板',0.,-.186*r,card_z,4.276*r,.214*r,1.219*r)
    patches=[]
    for i,v in enumerate((.03,.18,.5,.90)):
        x=(i-1.5)*1.024*r
        z=card_z
        box('中性样片 %d'%(i+1),x,-.062*r,z,.962*r,.04*r,1.015*r,mt[v])
        pts=[pixel(loc(x+u*r,-.042*r,z+w*r))for u,w in [(-.48,.506),(.48,.506),(.48,-.506),(-.48,-.506)]]
        patches.append(dict(diffuse_linear=v,centre=pixel(loc(x,-.042*r,z)),corners=pts))
    bpy.context.view_layer.update()
    return dict(model=Path(bpy.data.filepath).name,frame=sc.frame_current,camera=camera.name,
        foot_world_m=list(q),height_m=height,radius_m=r,foot_px=pixel(q),unit_m=unit,
        width=render.resolution_x,height=render.resolution_y,camera_facing_card_normal=list(front),
        targets=anchors,patches=patches,temporary_objects=len(group.objects),target=target,sun_sample_check=checks,
        coverage_limit='Sample normals and central directional rays only. No scene occlusion, soft sun or interreflection test. Prefer separate plates at one centre.',
        note='Reference response of this render only. Card coefficients are diffuse linear reflectances. Not a measured camera or a calibrated illuminant.')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("image",type=Path)
    ap.add_argument('--foot',required=True,nargs=3,type=float)
    ap.add_argument('--target',choices=['diffuse','metal','pair'],default='diffuse')
    ap.add_argument('--height',type=float,default=1.48)
    ap.add_argument('--radius',type=float,default=.132)
    ap.add_argument('--frame',type=int)
    ap.add_argument('--width',type=int)
    ap.add_argument('--samples',type=int,default=96)
    if '--' not in sys.argv or not bpy.app.background:
        raise RuntimeError('Run Blender in background with -- and arguments.')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    p=args.image.resolve()
    v1=p.with_suffix('.json')
    if p.suffix.lower()!='.png' or p.exists()or v1.exists():
        raise ValueError('Use an unused output path with a PNG extension.')
    sc=bpy.context.scene;v0=sc.render
    if args.frame is not None:sc.frame_set(args.frame)
    if args.width:
        if not 480<=args.width<=16384:raise ValueError("Check output width.")
        v0.resolution_y=round(v0.resolution_y*args.width/v0.resolution_x)
        v0.resolution_x=args.width
    v0.resolution_percentage=100
    if not 1<=args.samples<=4096:raise ValueError("Check sample count.")
    sc.cycles.samples=args.samples
    meta=rig(args.foot,args.height,args.radius,args.target)
    if args.target=='pair': print("Do not use paired spheres for quantitative measurements. Check the shadow diagnostics.",flush=True)
    p.parent.mkdir(parents=True,exist_ok=True)
    v0.filepath=str(p);v0.image_settings.file_format='PNG'
    v0.image_settings.color_depth='16';v0.image_settings.color_mode='RGB'
    v0.use_file_extension=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from blender_print import render_png
    meta['print']=render_png(bpy,sc,p)
    if not p.is_file()or p.stat().st_size<128:raise RuntimeError("No saved image.")
    with v1.open('x',encoding='utf8')as out:json.dump(meta,out,ensure_ascii=False,indent=2)
    print('OK',p,v1)
if __name__=='__main__':main()
