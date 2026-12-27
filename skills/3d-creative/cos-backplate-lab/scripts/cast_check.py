# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Probe a subject's standing area for geometric shadows from selected props.
Use from Blender in background mode. Writes a fresh JSON report only, never saves the scene.
"""
from pathlib import Path
import argparse, math, json, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

def arguments():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    ap.add_argument("--floor",required=True,help="Exact name of the ground mesh")
    ap.add_argument("--at",type=float,nargs=3,metavar=("X","Y","Z"),required=True,help="Approximate world foot point in metres")
    ap.add_argument("--span-cm",nargs=2,type=float,required=True,metavar=("WIDTH","DEPTH"))
    ap.add_argument("--grid",nargs=2,type=int,default=(31,15))
    ap.add_argument("--reach-m",type=float,default=.5)
    ap.add_argument("--range-m",type=float,default=25.)
    ap.add_argument("--epsilon-mm",type=float,default=1.)
    ap.add_argument("--collection",action="append",required=True,help="Collection of foreground blockers. Repeat this option for more.")
    ap.add_argument("--sun",help="Exact name of the SUN object. Can be omitted when there is only one.")
    ap.add_argument("--frames",nargs="+",type=int)
    if not bpy.app.background or "--" not in sys.argv:raise RuntimeError("Background Blender and -- required")
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.output.exists():raise FileExistsError(a.output)
    if not all(math.isfinite(v) for v in [*a.at,*a.span_cm,a.reach_m,a.range_m,a.epsilon_mm]):raise ValueError("Nonfinite input")
    if min(a.span_cm)<=0 or min(a.grid)<2 or min(a.reach_m,a.range_m,a.epsilon_mm)<=0:raise ValueError("Invalid dimensions")
    return a

def triangle_index(obj,dg):
    ev=obj.evaluated_get(dg)
    v0=ev.matrix_world.copy()
    return BVHTree.FromObject(obj,dg),v0,v0.inverted()

def ray(index,p,d,dist):
    tree,v0,inv=index
    v=inv.to_3x3()@d
    if v.length<1e-12:raise RuntimeError("Degenerate transform")
    hit=tree.ray_cast(inv@p,v.normalized(),dist*v.length)[0]
    return None if hit is None else v0@hit

def targets(a,scene):
    v1={};v0={}
    for name in a.collection:
        v2=bpy.data.collections.get(name)
        if not v2:raise KeyError(name)
        for ob in v2.all_objects:
            if ob.name not in scene.objects or ob.name==a.floor:continue
            if ob.type!="MESH":v0[ob.name]="not_mesh"
            elif ob.hide_render or not ob.visible_shadow:v0[ob.name]="hidden_or_shadow_disabled"
            else:v1[ob.name]=ob
    if not v1:raise ValueError("No eligible meshes")
    return list(v1.values()),v0

def sample(a,sc,idx):
    sc.frame_set(idx)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    cm=sc.camera
    if not cm or cm.data.type!="PERSP":raise ValueError("A perspective camera is required")
    unit=sc.unit_settings.scale_length
    if unit<=0:raise ValueError("Invalid unit scale")
    surf=sc.objects.get(a.floor)
    if surf is None or surf.type!="MESH":raise ValueError("A ground mesh is required")
    floor=triangle_index(surf,dg)
    lights=[o for o in sc.objects if o.type=="LIGHT" and o.data.type=="SUN" and not o.hide_render and (not a.sun or o.name==a.sun)]
    if len(lights)!=1:raise ValueError("Specify exactly one sunlight with --sun")
    src=lights[0]
    if src.data.energy<=0:raise ValueError("The selected SUN is off")
    up=Vector((0,0,1))
    sun=src.evaluated_get(dg).matrix_world.to_quaternion()@up
    if sun.z<=0:raise ValueError("Sun is not above the horizon")
    normal=cm.evaluated_get(dg).matrix_world.to_quaternion()@Vector((1,0,0))
    normal.z=0.
    if normal.length<1.e-6:raise ValueError("Camera right vector has no ground projection")
    normal.normalize();forward=up.cross(normal)
    aim=Vector(a.at)/unit;reach=a.reach_m/unit
    width,depth=(q*.01/unit for q in a.span_cm)
    nx,ny=a.grid
    entries=[];skipped=[]
    for j in range(ny):
        for i in range(nx):
            p=aim+normal*((i/(nx-1)-.5)*width)+forward*((j/(ny-1)-.5)*depth)
            hit=ray(floor,p+up*reach,-up,reach*2.)
            if hit is None:skipped.append([i,j]);continue
            entries.append((i,j,hit))
    if not entries:raise RuntimeError("No ground samples hit the surface")
    blockers,ignored=targets(a,sc)
    hits={};ids=set()
    for ob in blockers:
        m=triangle_index(ob,dg)
        for i,j,p in entries:
            q=ray(m,p+up*(.001*a.epsilon_mm/unit),sun,a.range_m/unit)
            if q is not None:
                hits[ob.name]=hits.get(ob.name,0)+1
                ids.add((i,j))
        del m
    r=sc.render
    def project(pt):
        v=world_to_camera_view(sc,cm,pt)
        if v.z<=0:raise ValueError("The station is behind the camera")
        return [round(uv*pix*.01*r.resolution_percentage,3)for uv,pix in [(v.x,r.resolution_x),(1.-v.y,r.resolution_y)]]
    foot=ray(floor,aim+up*reach,-up,reach*2)
    if foot is None:raise ValueError("No central contact")
    shadow=foot+(up-sun/sun.z)*(.20/unit)
    heights=[p.z*unit for i,j,p in entries]
    return dict(frame=idx,camera=cm.name,sun=src.name,unit_m=unit,
                height_range_mm=round((max(heights)-min(heights))*1000.,4),
                points=len(entries),misses=skipped,tested_meshes=len(blockers),ignored=ignored,
                toward_sun_world=list(sun),foot_m=list(foot*unit),foot_px=project(foot),
                shadow_tip_20_cm_on_horizontal_px=project(shadow),blocked_points=len(ids),
                blocked_by_mesh=hits,blocked_indices=sorted(ids))

def main():
    a=arguments();sc=bpy.context.scene
    if sc.render.use_border:raise ValueError("Use the full image for camera coordinates")
    original=sc.frame_current
    try:results=[sample(a,sc,k) for k in (a.frames or [original])]
    finally:sc.frame_set(original)
    data=dict(model=Path(bpy.data.filepath).name,grid=a.grid,span_cm=a.span_cm,collections=a.collection,
              note="Camera-ground grid, top-left pixel origin. Geometric rays only. Check instance collections, render-only modifiers, transparency, holdouts and lighting in a full render.",
              radius_m=a.range_m,frames=results)
    a.output.parent.mkdir(exist_ok=True,parents=True)
    with a.output.open("x",encoding="utf8")as f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
    print("CHECK",[(d["frame"],d["points"],len(d["misses"]),d["blocked_points"],d["height_range_mm"])for d in results],flush=True)
if __name__=="__main__":main()
