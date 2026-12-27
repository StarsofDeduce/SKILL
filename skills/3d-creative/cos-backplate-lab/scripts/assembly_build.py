# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Opt-in construction helpers. Call these on a working copy, never during inspection."""
from pathlib import Path
import sys
import math
import bpy
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assembly_scene import SLOT, evaluated, mm
from assembly_metrics import layout, require, scalar


def unit_scale(obj):
    a = obj.matrix_world.to_3x3()
    require(a.determinant() > 0 and
            all(abs(a.col[k].length-1)<1e-5 for k in range(3)) and
            all(abs(a.col[k].dot(a.col[(k+1)%3])) < 1e-5 for k in range(3)),
            "Use a working copy without scale, mirror or shear")


def row(source, spec, *, collection=None, pose=None):
    """Instance a real module at planned centers. Source geometry stays editable."""
    require(source.type=="MESH" and spec.get("kind")=="row", "Expected a mesh and a row plan")
    name=spec["object"]
    require(name and name not in bpy.data.objects, "Choose a new object name")
    slots,_=layout(spec)
    unit_scale(source)
    ctx=bpy.context
    factor=mm(ctx.scene)
    matrix=pose if pose is not None else Matrix.Identity(4)
    require(matrix.size==4 if hasattr(matrix,'size') else len(matrix)==4, "Expected a 4x4 pose")
    with evaluated(source,ctx.evaluated_depsgraph_get()) as (mesh,_):
        require(mesh.attributes.get(SLOT) is None,"Reserved attribute on the source mesh")
        xs=[q.co.x*factor for q in mesh.vertices]
        width=max(xs)-min(xs)
        require(abs(width-spec["width_mm"]) <= scalar(spec["tolerance_mm"], "tolerance_mm", 0),
                "Set width_mm from the full module including trim")
        center=(max(xs)+min(xs))/2
    data=bpy.data.meshes.new(name+" points")
    group=bpy.data.node_groups.new(name+" repeat","GeometryNodeTree")
    obj=bpy.data.objects.new(name,data)
    try:
        (collection if collection is not None else ctx.scene.collection).objects.link(obj)
        obj.matrix_world=matrix
        unit_scale(obj)
        data.from_pydata([((x-center)/factor,0,0) for x in slots.values()],[],[])
        data.update()
        attribute=data.attributes.new(SLOT,'INT','POINT')
        for item,key in zip(attribute.data,slots):
            item.value=key
        group.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
        group.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
        def node(t,x,y):
            a=group.nodes.new(t)
            a.location=(x,y)
            return a
        entry=node("NodeGroupInput",-470,215)
        origin=node("GeometryNodeObjectInfo",-470,-15)
        origin.transform_space='ORIGINAL'
        origin.inputs["Object"].default_value=source
        origin.inputs["As Instance"].default_value=False
        copies=node("GeometryNodeInstanceOnPoints",-185,215)
        bake=node("GeometryNodeRealizeInstances",60,215)
        exit_node=node("NodeGroupOutput",320,215)
        connect=group.links.new
        connect(entry.outputs["Geometry"],copies.inputs["Points"])
        connect(origin.outputs["Geometry"],copies.inputs["Instance"])
        connect(copies.outputs["Instances"],bake.inputs["Geometry"])
        connect(bake.outputs["Geometry"],exit_node.inputs["Geometry"])
        modifier=obj.modifiers.new("Measured repeat","NODES")
        modifier.node_group=group
        ctx.view_layer.update()
        return obj
    except Exception:
        bpy.data.objects.remove(obj,do_unlink=True)
        if not data.users:
            bpy.data.meshes.remove(data)
        if not group.users:
            bpy.data.node_groups.remove(group)
        raise


def soften(obj, width_mm, *, segments=4, angle_deg=40):
    """Place a measured bevel after the existing cuts. Evaluate the silhouette separately."""
    require(obj.type=="MESH" and obj.library is None and obj.mode=="OBJECT","Use an editable mesh in object mode")
    unit_scale(obj)
    require(type(segments) is int and 2<=segments<=64,"Expected 2 to 64 segments")
    width=scalar(width_mm,"width_mm",1e-6)
    limit=scalar(angle_deg,"angle_deg",0)
    require(limit<180,"Angle must be less than 180 degrees")
    key="Edge finish (mm)"
    require(not obj.modifiers.get(key),"Already added, adjust the existing finish")
    m=obj.modifiers.new(key,'BEVEL')
    try:
        m.affect='EDGES'
        m.limit_method='ANGLE'
        m.angle_limit=math.radians(limit)
        m.width=width/mm(bpy.context.scene)
        m.segments=segments
        m.use_clamp_overlap=True
        m.harden_normals=True
        return m
    except Exception:
        obj.modifiers.remove(m)
        raise


def hang(fabric, collider, group, *, clearance_mm, quality=7):
    """Attach the native solver on a working copy. No bake or frame change."""
    from cloth_fit import attach
    return attach(bpy.context.scene, fabric, collider, group, clearance_mm, quality)
