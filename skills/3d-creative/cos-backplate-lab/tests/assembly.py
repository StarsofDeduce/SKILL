"""Run deterministic physical checks without a DCC host."""
import copy
import json
import sys
import tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"scripts"))
import assembly_metrics as mathfit
import detail_gate as gate

def rejected(call):
    try:
        call()
    except (ValueError,KeyError,RuntimeError,TypeError,AssertionError):
        return
    raise AssertionError("Bad measurement was accepted")


def main():
    raw=(root/"templates/assembly.json").read_bytes()
    plan=mathfit.strict_json(raw)
    mount,drive,_,row,_=mathfit.validate(plan)
    x=(1.,0.,0.)
    y=(0.,1.,0.)
    z=(0.,0.,1.)
    negz=(0.,0.,-1.)
    origin=(0.,0.,0.)
    assert mathfit.joint(mount,((.2,.1,.15),negz),(origin,z))[1]==[]
    assert "contact-angle" in mathfit.joint(mount,(origin,z),(origin,z))[1]
    assert "lateral-offset" in mathfit.joint(mount,(x,negz),(origin,z))[1]
    assert "gap-or-overlap" in mathfit.joint(mount,(z,negz),(origin,z))[1]
    assert mathfit.joint(drive,((0,0,5),negz),(origin,z))[1]==[]
    assert mathfit.joint(drive,((0,0,9),z),(origin,z))[1]==["axial-position"]
    assert mathfit.joint(drive,((0,0,5),y),(origin,z))[1]==["axis-angle"]
    assert mathfit.joint(drive,((.5,0,0),z),(origin,z))[1]==["off-axis"]
    rejected(lambda:mathfit.joint(mount,(origin,origin),(origin,z)))
    rejected(lambda:mathfit.joint(mount,([0,0,float("nan")],negz),(origin,z)))
    rejected(lambda:mathfit.joint(dict(mount,radial_mm=-1),(origin,z),(origin,negz)))
    rejected(lambda:mathfit.strict_json('{"id":0,"id":1}'))
    rejected(lambda:mathfit.strict_json('{"x":Infinity}'))
    rejected(lambda:mathfit.validate(dict(plan,checks=[drive,drive])))
    rejected(lambda:mathfit.validate(dict(plan,checks=[])))
    rejected(lambda:mathfit.layout(dict(row,count=True)))
    rejected(lambda:mathfit.layout(dict(row,keepout_mm=[[100,0]])))
    slots,_=mathfit.layout(row)
    assert list(slots)==[0,1,2,6,7,8]
    envelopes={k:(x-60,x+60) for k,x in slots.items()}
    assert not mathfit.measure_row(row,envelopes)[1]
    bad=dict(envelopes)
    bad.pop(0)
    bad[1]=(810,1010)
    bad[5]=(2480,2600)
    assert set(mathfit.measure_row(row,bad)[1])=={"missing_slots","extra_slots","outside_tolerance",
                    "width_mismatch","keepout_intrusions","overlaps"}
    with tempfile.TemporaryDirectory() as folder:
        scene=Path(folder)/"carriage.blend"
        job=Path(str(scene)+".fit.json")
        sample=dict(frame=4,source_sha256="saved-scene")
        gate.verify_assembly(sample,scene)
        job.write_bytes(raw)
        rejected(lambda:gate.verify_assembly(sample,scene))
        report=dict(schema="cos-assembly-result-1",frame=4,scene_sha256="saved-scene",
                    plan_sha256=gate.hashfile(job),within_limits=True,
                    checks=[dict(id=drive["id"],kind="drive",measured={"radial_mm":0},issues=[])])
        sample["assembly"]=report
        gate.verify_assembly(sample,scene)
        report["within_limits"]=False
        rejected(lambda:gate.verify_assembly(sample,scene))
        report["within_limits"]=True
        job.write_bytes(raw+b"\n")
        rejected(lambda:gate.verify_assembly(sample,scene))
        job.unlink()
        rejected(lambda:gate.verify_assembly(sample,scene))
        gate.verify_assembly(sample,None,archive=True)
    print("ASSEMBLY_MATH_OK")


if __name__=="__main__":
    main()
