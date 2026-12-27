"""Offline numerical checks, plus optional checks on a completed, read-only series."""
from pathlib import Path
import argparse
import importlib.util
import math
import json
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("lab_delta", ROOT/"scripts"/"light_delta.py")
delta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(delta)


def test(valid, msg):
    if not valid:
        raise RuntimeError(msg)


def reject(call, text):
    try:
        call()
    except ValueError as error:
        test(text in str(error), f"Unexpected error: {error}")
        return
    raise RuntimeError("Invalid input accepted")


def arithmetic():
    for k in [.0001, 1., 1500.]:
        v = delta.response(4*k, k, 4*k)
        test(v['state']=='brighter_with_light' and abs(v['change_ev']-2.) < 1e-10, 'EV ratio')
        test(math.isclose(v['removed_fraction'],.75), 'Linear fraction')
    test(delta.response(1.,2.,1.)['state']=='darker_with_light', 'Sign')
    test(delta.response(1.,.995,1.005)['state']=='inconclusive', 'Small signal')
    test(delta.response(1.,.1,2.)['state']=='repeat_unstable', 'Unstable baseline')
    test(delta.response(1.,.99,1.07)['state']=='inconclusive', 'Overlaps margin')
    for value in [0.,-2.,float('inf'),float('nan')]:
        reject(lambda:delta.response(1.,value,1.), 'finite')
    reject(lambda:delta.response(1.,.8,1.,margin=.3,repeat_limit=.2),'tolerance')
    print('OK  exposure ratios, linear fraction, sign, deadband, instability and invalid readings')


def files(source):
    baseline = delta.read_series(source)
    test(len(baseline['samples'])==6 and len(baseline['cards'])==4, 'Incomplete measurements')
    with tempfile.TemporaryDirectory(prefix="probe-check-") as directory:
        p = Path(directory)
        reject(lambda:delta.read_series(p),'complete local series')
        for f in ['series.json','station.json']:
            shutil.copyfile(source/f,p/f)
        manifest = delta.load(p/'series.json')
        manifest['files'][0]['hidden'] = True
        (p/'series.json').write_text(json.dumps(manifest),encoding="utf8")
        reject(lambda:delta.read_series(p),'sample order')
        shutil.copyfile(source/'series.json',p/'series.json')
        (p/'base.exr').write_bytes(b'incomplete')
        reject(lambda:delta.read_series(p),'fingerprint mismatch')
        (p/'station.json').write_bytes(b'{}')
        reject(lambda:delta.read_series(p),'geometry changed')
    print('OK  6 taps, 4 chips, missing files, switched controls, damaged EXR and stale station')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--series',type=Path)
    opt=ap.parse_args()
    arithmetic()
    if opt.series:
        files(opt.series)
