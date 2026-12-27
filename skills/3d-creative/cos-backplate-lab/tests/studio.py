"""Independent fixtures for the lamp mark calculator. Run with python -B."""
import copy
import json
import math
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path


tool = Path(__file__).resolve().parents[1] / 'scripts' / 'lamp_marks.py'
measure = runpy.run_path(str(tool))['measure']


def check(ok, name):
    if not ok:
        raise RuntimeError(name)


def fixture(sign):
    # 1000 pixels per unit of lens tangent. Shifted gate, height 1.2 m, range 6 m.
    cam = dict(size=[1200, 720], position_m=[-6, 0, 1.2], forward=[1, 0, 0],
               right=[0, 1, 0], up=[0, 0, 1], center_px=[617, 328],
               focal_mm=30, sensor_mm=36)
    records = [dict(name='A', frame=7, unit_m=.01, camera=cam)]
    ground = dict(camera='A', frame=7, unit_m=.01, sun='B', foot_m=[0, 0, 0],
                  toward_sun_world=[.6*sign, 0, .8], foot_px=[617, 528],
                  shadow_tip_20_cm_on_horizontal_px=[617-25*sign, 528])
    return records, dict(frames=[ground])


def main():
    for sign in (-1, 1):
        c, d = fixture(sign)
        r = measure(c, d, 7, 1.2, 2.5, 2)
        check(math.dist(r['lamp_center_m'], [1.5*sign, 0, 3.2]) < 1e-10, 'centre')
        check(math.dist(r['sun_shadow_xy_m'], [-.15*sign, 0]) < 1e-10, 'sun')
        check(math.dist(r['lamp_shadow_xy_m'], [-.10*sign, 0]) < 1e-10, 'lamp')
        check(abs(r['shadow_gap_mm']-50) < 1e-9, 'gap')
        check(abs(r['disk_diameter_m']-.08727532464) < 1e-9, 'angle')
        far = measure(c, d, 7, 1.2, 250)
        check(far['shadow_gap_mm'] < 1 and far['disk_diameter_m'] is None, 'far source')
    for key, wrong in [('camera', 'Other'), ('unit_m', 1), ('frame', 8),
                       ('foot_px', [500, 528]), ('toward_sun_world', [0, 0, -1]),
                       ('foot_m', [0, 0, float('nan')]),
                       ('shadow_tip_20_cm_on_horizontal_px', [617, 528])]:
        bad = copy.deepcopy(d)
        bad['frames'][0][key] = wrong
        try:
            measure(c, bad, 7, 1.2, 2.5)
        except ValueError:
            continue
        raise RuntimeError('Accepted mismatched ' + key)
    with tempfile.TemporaryDirectory() as root:
        a, b, out = (Path(root)/n for n in ('camera.json', 'cast.json', 'marks.json'))
        a.write_text(json.dumps(c), encoding='utf8')
        b.write_text(json.dumps(d), encoding='utf8')
        cmd = [sys.executable, '-B', str(tool), str(a), str(b), str(out),
               '--frame', '7', '--height-m', '1.2', '--reach-m', '2.5']
        subprocess.run(cmd, capture_output=True, check=True)
        saved = out.read_bytes()
        check(json.loads(saved)['lamp_center_m'] == [1.5, 0.0, 3.2], 'file')
        check(subprocess.run(cmd, capture_output=True).returncode != 0 and
              saved == out.read_bytes(), 'overwrite')
    print('OK  studio coordinates, frame match, geometry, angular size and file protection')


if __name__ == '__main__':
    main()
