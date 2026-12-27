# SPDX-FileCopyrightText: 2026 COS Backplate Lab contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# Provided without warranty. See LICENSES/GPL-3.0-or-later.txt.

"""Optional live geometry regression, intended for a fresh background Blender process."""
from pathlib import Path
import json
import os
import sys
import math
import bpy
from mathutils import Matrix
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
import assembly_scene as check
import assembly_build as build

def box(name,location,widths):
    bpy.ops.mesh.primitive_cube_add(size=1,location=location)
    obj=bpy.context.object
    obj.name=name
    for v in obj.data.vertices:
        v.co.x*=widths[0]
        v.co.y*=widths[1]
        v.co.z*=widths[2]
    obj.data.update()
    return obj

def empty(name,p):
    ob=bpy.data.objects.new(name,None)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=p
    return ob

def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a blank background process")
    assert __debug__
    s=bpy.context.scene
    s.unit_settings.system="METRIC"
    s.unit_settings.scale_length=1
    plan=json.loads((root/"templates/assembly.json").read_text("utf8"))
    foot=empty("Wall lamp contact",(0,.00012,0))
    empty("Bracket seat",(0,0,0))
    pin=empty("Pin center",(1,.003,0))
    empty("Bearing center",(1,0,0))
    shell=box("Housing",(1,0,0),(.34,.2,.19))
    build.soften(shell,2,segments=4)
    module=box("Module",(-3.2,0,0),(.12,.08,.4))
    row=build.row(module,plan["checks"][3],pose=Matrix.Translation((-2,1,0)))
    ledge=box("Window ledge",(0,1.5,.52),(.8,.12,.25))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=5,y_subdivisions=7,size=1,location=(0,1.7,.6))
    fabric=bpy.context.object
    fabric.name="Curtain"
    for v in fabric.data.vertices:
        v.co=(v.co.x,0,v.co.y)
    fabric.data.update()
    fabric.vertex_groups.new(name="Rail").add([v.index for v in fabric.data.vertices if v.co.z>.499],1.0,"REPLACE")
    build.hang(fabric,ledge,"Rail",clearance_mm=5)
    s.frame_set(1)
    bpy.context.view_layer.update()
    def run():
        return check.measure(bpy,plan)
    def failures():
        return {r['id']:r['issues'] for r in run()['checks'] if r['issues']}
    stats=run()
    print("ORIGINAL",json.dumps(stats),flush=True)
    assert stats["within_limits"],stats
    assert stats['checks'][2]['measured']['polygons']>6
    assert stats['checks'][3]['measured']['observed_count']==6
    # Move a bearing off the pin, reverse a mating face, break the row and move the collider.
    pin.location.x+=.003
    foot.rotation_euler.z=math.pi
    row.scale.x=.8
    ledge.location.y=1.7
    bpy.context.view_layer.update()
    problems=failures()
    print("FAULTS",problems,flush=True)
    assert "off-axis" in problems['rod']
    assert "contact-angle" in problems["lamp-foot"]
    assert "width_mismatch" in problems["wall-rhythm"]
    assert "cloth-penetration" in problems["curtain"]
    pin.location.x=1
    foot.rotation_euler.z=0
    row.scale.x=1
    ledge.location.y=1.5
    # Verify a true open boundary with a declared solid.
    bad=box("Open housing",(4,0,0),(.1,.1,.1))
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(bad.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[0]],context='FACES_ONLY')
    bm.to_mesh(bad.data)
    bm.free()
    bad.data.update()
    plan["checks"][2]["object"]=bad.name
    assert "boundary-on-solid" in failures()["cover"]
    plan["checks"][2]["closed"]=False
    assert run()["within_limits"]
    plan["checks"][2].update(object=shell.name,closed=True)
    bad.hide_render=True
    # Missing identity and impossible geometry must yield a nonpassing record.
    plan["checks"][0]["a"]["object"]="not-an-existing-anchor"
    assert failures()=={"lamp-foot":["not-measured"]}
    plan["checks"][0]["a"]["object"]=foot.name
    assert run()["within_limits"]
    # Two directions never turn one marker into two independent probes.
    pair=plan["checks"][0]
    prior=pair["b"]
    pair["b"]=dict(pair["a"],axis=[0,1,0],at=[0,0,0])
    assert failures()["lamp-foot"]==["not-measured"]
    pair["b"]=prior
    # Rigid scene translation must not change containment classifications.
    cloth=plan["checks"][-1]
    only=dict(schema="cos-assembly-1",checks=[cloth])
    for x,y,z in ((0.,0.,0.),(0.,0.,10.),(4.,4.,4.),(-10.,-10.,-10.),(100.,100.,100.)):
        fabric.location=(x,1.7+y,z+.6)
        ledge.location=(x+.65,1.85+y,z+.52)
        ledge.rotation_euler.z=-math.pi/4
        assert check.measure(bpy,only)["within_limits"]
        ledge.rotation_euler.z=0
        ledge.location=(x,1.7+y,z+.52)
        assert check.measure(bpy,only)["checks"][0]["issues"]==["cloth-penetration"]
    fabric.location=(0,1.7,.6)
    ledge.location=(0,1.5,.52)
    # A merged input slot cannot pass as two distinct occurrences.
    attr=row.data.attributes[check.SLOT]
    slot=attr.data[1].value
    attr.data[1].value=attr.data[0].value
    row.data.update()
    assert failures()["wall-rhythm"]==["not-measured"]
    row.data.attributes[check.SLOT].data[1].value=slot
    row.data.update()
    assert run()["within_limits"]

    print("ASSEMBLY_BLENDER_OK",bpy.app.version_string,flush=True)
    # Saving a fresh fixture is optional. It never overwrites an existing file.
    if "--" in sys.argv:
        target=Path(sys.argv[sys.argv.index("--")+1]).resolve()
        if target.suffix!=".blend" or target.exists() or check.sidecar(target).exists() or target.is_relative_to(root):
            raise ValueError("Choose a new .blend outside the package")
        target.parent.mkdir(exist_ok=True,parents=True)
        s.render.resolution_percentage=100
        s.render.resolution_x=320
        s.render.resolution_y=192
        s.render.engine="CYCLES"
        s.render.filepath=str(target.parent/"preview")
        s.cycles.samples=1
        s.cycles.use_denoising=False
        s.render.use_compositing=False
        s.render.use_sequencer=False
        bpy.ops.wm.save_as_mainfile(filepath=str(target),check_existing=False)
        with check.sidecar(target).open("x",encoding="utf8") as f:
            json.dump(plan,f,indent=2)

if __name__=="__main__":
    main()
