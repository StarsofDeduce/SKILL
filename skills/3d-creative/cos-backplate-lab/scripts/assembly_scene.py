# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Read evaluated Blender geometry. Standalone usage in references/22-assembly.md."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from assembly_metrics import (require, vector, scalar, band, joint, strict_json,
                              measure_row, validate)

SLOT = "cos_assembly_slot"


def mm(scene):
    return scalar(scene.unit_settings.scale_length, "Scene unit", 1e-15) * 1000


def unique(scene, name):
    require(isinstance(name, str) and name, "Missing object name")
    obj = scene.objects.get(name)
    require(obj is not None, "Missing object: "+name)
    require(sum(o.name == name for o in scene.objects) == 1, "Ambiguous object "+name)
    return obj


@contextmanager
def evaluated(obj, deps):
    require(not any(m.show_viewport != m.show_render for m in obj.modifiers),
            "Match modifier visibility between viewport and render: "+obj.name)
    ev = obj.evaluated_get(deps)
    require(ev.type in {"MESH","CURVE","SURFACE","FONT"}, "Mesh required: "+obj.name)
    mesh = ev.to_mesh(preserve_all_data_layers=True, depsgraph=deps)
    try:
        require(mesh is not None and len(mesh.vertices) > 0, "Empty evaluated mesh: "+obj.name)
        yield mesh, ev.matrix_world.copy()
    finally:
        ev.to_mesh_clear()


def marker_key(m):
    """Identity is independent of axis direction and vertex enumeration."""
    if "vertices" in m:
        return (m["object"],"verts",tuple(sorted(m["vertices"])))
    return (m["object"],"position",vector(m.get("at",[0,0,0])))


def anchor(spec, scene, deps, normal):
    from mathutils import Vector
    require(isinstance(spec, dict), "An anchor must be an object")
    require(not (set(spec) - {"object","at","vertices","axis"}), "Unknown anchor field")
    obj = unique(scene, spec["object"])
    ev = obj.evaluated_get(deps)
    mat = ev.matrix_world.copy()
    axis = Vector(vector(spec["axis"]))
    orient = mat.to_3x3()
    require(abs(orient.determinant()) > 1e-14, "Non-invertible transform")
    axis = (orient.inverted().transposed() if normal else orient) @ axis
    require(axis.length > 1e-12, "Zero axis")
    if "vertices" in spec:
        require("at" not in spec, "Use vertices or at, not both")
        ids = spec["vertices"]
        require(isinstance(ids,list) and ids and all(type(i) is int and i>=0 for i in ids)
                and len(set(ids))==len(ids), "Expected distinct vertex indices")
        with evaluated(obj,deps) as (mesh, _):
            require(max(ids) < len(mesh.vertices), "Missing evaluated anchor vertex")
            co = sum((mesh.vertices[i].co for i in ids), Vector((0,0,0))) / len(ids)
    else:
        co = Vector(vector(spec.get("at",[0,0,0])))
    return [float(x)*mm(scene) for x in mat @ co], list(axis)


def topology(mesh):
    import bmesh
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        result = dict(vertices=len(bm.verts), polygons=len(bm.faces),
                      open_edges=sum(e.is_boundary for e in bm.edges),
                      nonmanifold_vertices=sum(not v.is_manifold for v in bm.verts),
                      invalid_edges=sum(not e.is_manifold and not e.is_boundary for e in bm.edges),
                      inconsistent_winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
                      loose_vertices=sum(not v.link_edges for v in bm.verts),
                      zero_faces=sum(f.calc_area()<=1e-14 for f in bm.faces))
        if len(bm.faces):
            result["oriented_volume_bu3"] = bm.calc_volume(signed=True)
        return result
    finally:
        bm.free()


def structural(spec, scene, deps):
    obj = unique(scene,spec["object"])
    closed = spec["closed"]
    require(type(closed) is bool, "closed must be a boolean")
    with evaluated(obj,deps) as (mesh,mat):
        result = topology(mesh)
        issues = [key for key in ("zero_faces","invalid_edges","inconsistent_winding","loose_vertices")
                  if result[key]]
        if not result["polygons"]:
            issues.append("no-faces")
        if result["nonmanifold_vertices"]:
            issues.append("nonmanifold-vertices")
        if closed and result["open_edges"]:
            issues.append("boundary-on-solid")
        if closed and result.get("oriented_volume_bu3",0) <= 0:
            issues.append("orientation-or-volume")
        if abs(mat.to_3x3().determinant()) < 1e-14:
            issues.append("collapsed-transform")
        if "arc" in spec or "radius_mm" in spec:
            ids=spec["arc"]
            require(isinstance(ids,list) and len(ids)==3 and len(set(ids))==3 and
                    all(type(i) is int and 0<=i<len(mesh.vertices) for i in ids), "Need three arc vertices")
            low,high=band(spec["radius_mm"],"radius_mm",0)
            a,b,c=[mat @ mesh.vertices[i].co for i in ids]
            twice=(b-a).cross(c-a).length
            require(twice > 1e-18, "Degenerate witness arc")
            rad=(a-b).length*(a-c).length*(b-c).length*mm(scene)/(2*twice)
            result["arc_radius_mm"]=rad
            if not low<=rad<=high:
                issues.append("edge-radius")
        return result,issues


def row(spec,scene,deps):
    obj=unique(scene,spec["object"])
    require(obj.type=="MESH","Expected a mesh-based row")
    source_attr=obj.data.attributes.get(SLOT)
    expected_input=None
    if source_attr and not obj.data.polygons:
        require(source_attr.domain=="POINT" and source_attr.data_type=="INT", "Invalid slot type")
        seq=[x.value for x in source_attr.data]
        expected_input=set(seq)
        require(len(expected_input)==len(seq),"Duplicate input slot on the point carrier")
    with evaluated(obj,deps) as (mesh,mat):
        group=mesh.attributes.get(SLOT)
        require(group and group.domain=='POINT' and group.data_type=='INT',
                "Missing evaluated integer slot attribute "+SLOT)
        require(len(mesh.polygons)>0,"Instances must be evaluated as geometry")
        xyz=mat.to_3x3()
        require(abs(xyz.determinant())>1e-14,"Collapsed row")
        axis=xyz.col[0].normalized()
        factor=mm(scene)
        extent={}
        for v,marker in zip(mesh.vertices, group.data):
            slot=marker.value
            value=(xyz @ v.co).dot(axis)*factor
            if slot in extent:
                a,b=extent[slot]
                extent[slot]=min(a,value),max(b,value)
            else:
                extent[slot]=(value,value)
        require(extent,"No instances found")
        seen=set()
        used=set()
        for polygon in mesh.polygons:
            ids={group.data[k].value for k in polygon.vertices}
            require(len(ids)==1, "One face spans several slots")
            require(polygon.area>0,"Zero-area module face")
            seen.update(ids)
            used.update(polygon.vertices)
        require(seen==extent.keys() and len(used)==len(mesh.vertices),
                "A slot or loose point has no surface")
        require(expected_input is None or seen==expected_input,"Output slots and source carrier differ")
        return measure_row(spec,extent)


def drape(spec, scene, deps):
    """Keep the v1.2.0 plan and report contract for cloth checks."""
    from cloth_fit import inspect
    return inspect(spec, scene, deps)


def tidy(x):
    if isinstance(x,dict):
        return {k:tidy(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):
        return [tidy(v) for v in x]
    if isinstance(x,float):
        return round(scalar(x),6)
    return x


def measure(bpy,plan):
    entries=validate(plan)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    result=[]
    for spec in entries:
        mode=spec["kind"]
        try:
            if mode in {"drive","mount"}:
                require(marker_key(spec["a"])!=marker_key(spec["b"]),"Duplicated measurement point")
                vals,errors=joint(spec,*(anchor(spec[q],scene,deps,mode=="mount") for q in ("a","b")))
            else:
                vals,errors={"cloth":drape,"row":row,"shell":structural}[mode](spec,scene,deps)
            record=dict(id=spec["id"],kind=mode,measured=tidy(vals),issues=errors)
        except (AttributeError,KeyError,TypeError,RuntimeError,ValueError,IndexError,OverflowError) as e:
            record=dict(id=spec["id"],kind=mode,issues=["not-measured"],reason=str(e))
        result.append(record)
    return dict(schema="cos-assembly-result-1",frame=scene.frame_current,unit_mm=mm(scene),
                checks=result,within_limits=all(not r["issues"] for r in result))


def sidecar(scene_file):
    return Path(str(scene_file)+".fit.json")


def snapshot(bpy,source):
    path=sidecar(source)
    if not path.exists() and not path.is_symlink():
        return None
    require(path.is_file() and not path.is_symlink(), "Expected an ordinary assembly plan")
    data=path.read_bytes()
    report=measure(bpy,strict_json(data.decode("utf-8-sig")))
    report["plan_sha256"]=hashlib.sha256(data).hexdigest()
    return report


def check_before(bpy,source,subjects,output=None):
    report=snapshot(bpy,source)
    if report is None:
        return
    report['scene_sha256']=subjects['source_sha256']
    if output is not None:
        with (output/"assembly.json").open("x",encoding="utf8") as dst:
            json.dump(report,dst,indent=2,ensure_ascii=False,allow_nan=False)
    bad=[row["id"] for row in report["checks"] if row["issues"]]
    require(not bad,"Fix assembly checks: "+", ".join(bad[:10]))
    subjects["assembly"]=report


def main():
    import bpy
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",required=True,type=Path)
    ns=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    require(bpy.data.filepath and not bpy.data.is_dirty,"Open a saved, unchanged working copy")
    source=Path(bpy.data.filepath)
    report=snapshot(bpy,source)
    require(report is not None, "Missing plan: "+sidecar(source).name)
    with source.open("rb") as fp:
        report["scene_sha256"]=hashlib.file_digest(fp,"sha256").hexdigest()
    ns.out.parent.mkdir(exist_ok=True,parents=True)
    with ns.out.open("x",encoding="utf8") as f:
        json.dump(report,f,ensure_ascii=False,allow_nan=False,indent=2)
    require(report["within_limits"],"Review failed rows in the assembly report")
    print("ASSEMBLY_OK",len(report["checks"]))


if __name__=="__main__":
    main()
