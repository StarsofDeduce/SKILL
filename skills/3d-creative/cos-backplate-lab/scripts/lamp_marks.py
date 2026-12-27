"""Place a finite source on the line from a studio target to the virtual sun.

Inputs are Blender camera_blender and cast_check reports from the SAME shot.
No editor, external libraries, network calls, or changes to inputs.
"""
import argparse
import json
import math
from pathlib import Path


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def number(x, label):
    require(type(x) in (int, float) and math.isfinite(x), 'Invalid ' + label)
    return float(x)


def vector(row, key, n=3):
    xs = row[key]
    require(isinstance(xs, list) and len(xs) == n, 'Bad vector ' + key)
    return tuple(number(x, key) for x in xs)


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def select(rows, frame):
    require(isinstance(rows, list), 'Expected a list of frame records')
    chosen = [r for r in rows if type(r['frame']) is int and r['frame'] == frame]
    require(len(chosen) == 1, 'Need exactly one record for requested frame in each input')
    return chosen[0]


def to_shared(v):
    # Blender world input to the coordinates emitted by camera_blender.py
    return v[1], v[0], v[2]


def measure(cameras, casts, frame, height, reach, width_deg=None):
    height = number(height, 'target height')
    reach = number(reach, 'distance from target to source')
    require(height >= 0 and reach > 0, 'Expected non-negative height and positive reach')
    if width_deg is not None:
        require(0 < number(width_deg, 'full angle') < 180, 'Full angle outside (0,180)')
    row = select(cameras, frame)
    cast = select(casts['frames'], frame)
    require(row['name'] and row['name'] == cast['camera'], 'Camera names differ')
    unit = number(row['unit_m'], 'unit scale')
    require(unit > 0 and unit == number(cast['unit_m'], 'cast scale'), 'Unit mismatch')
    c = row['camera']
    right, up, forward = (vector(c, k) for k in ('right', 'up', 'forward'))
    for a, b in ((right, up), (up, forward), (forward, right)):
        require(abs(math.hypot(*a)-1) < 1e-4 and abs(dot(a, b)) < 1e-4,
                'Invalid camera basis')
    origin = vector(c, 'position_m')
    w, h = vector(c, 'size', 2)
    cx, cy = vector(c, 'center_px', 2)
    f, gate = (number(c[k], k) for k in ('focal_mm', 'sensor_mm'))
    require(min(w, h, f, gate) > 0, 'Invalid lens or gate')
    scale = w * f / gate
    foot = to_shared(vector(cast, 'foot_m'))
    sun = to_shared(vector(cast, 'toward_sun_world'))
    norm = math.hypot(*sun)
    require(abs(norm-1) < 1e-4 and sun[2] > 1e-6, 'Need unit vector above horizon')
    sun = tuple(k/norm for k in sun)
    line = tuple(a-b for a, b in zip(foot, origin))
    distance = math.hypot(*line[:2])
    require(distance > 1e-6, 'No camera-to-foot baseline on the floor')
    # Shared axes are Y,X,Z. A camera looking down shared +X sees +Y to the right.
    away = line[0]/distance, line[1]/distance, 0.0
    side = -away[1], away[0], 0.0

    def pixel(ray):
        depth = dot(ray, forward)
        require(depth > 0, 'Cannot cross-check a point behind camera')
        s = scale/depth
        return cx+s*dot(ray, right), cy-s*dot(ray, up)

    # A displaced second point detects accidental axis swaps and mixed reports.
    tip = tuple(line[i] - .2*sun[i]/sun[2] for i in range(2)) + (line[2],)
    err = max(math.dist(pixel(line), vector(cast, 'foot_px', 2)),
              math.dist(pixel(tip), vector(cast, 'shadow_tip_20_cm_on_horizontal_px', 2)))
    require(err <= .5, 'Ground projection mismatch above half a pixel')
    x, y, z = dot(sun, side), dot(sun, away), sun[2]
    lamp = (x*reach, y*reach, height+z*reach)
    require(lamp[2] > .2, 'Lamp centre must clear the 20 cm test mark')
    shadow = [-.2*x/z, -.2*y/z]
    finite = [-.2*k/(lamp[2]-.2) for k in lamp[:2]]
    return dict(frame=frame, camera=row['name'], sun=cast['sun'], max_error_px=err,
                axes='metres from foot: camera-right facing mark, away from camera, up',
                camera_m=[0.0, -distance, -line[2]], target_m=[0.0, 0.0, height],
                toward_source=[x, y, z], lamp_center_m=lamp,
                elevation_deg=math.degrees(math.atan2(z, math.hypot(x, y))),
                disk_diameter_m=None if width_deg is None else 2*reach*math.tan(math.radians(width_deg)/2),
                sun_shadow_xy_m=shadow, lamp_shadow_xy_m=finite,
                shadow_gap_mm=1000*math.dist(shadow, finite),
                note='Ideal horizontal floor and vertical 20 cm pin. Test actual flags, visibility and light output separately.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('camera', type=Path)
    parser.add_argument('cast', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--frame', type=int, required=True)
    parser.add_argument('--height-m', type=float, required=True)
    parser.add_argument('--reach-m', type=float, required=True)
    parser.add_argument('--disk-deg', type=float)
    arg = parser.parse_args()
    try:
        cameras = json.loads(arg.camera.read_text(encoding='utf-8-sig'))
        cast = json.loads(arg.cast.read_text(encoding='utf-8-sig'))
        result = measure(cameras, cast, arg.frame, arg.height_m, arg.reach_m, arg.disk_deg)
        body = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        with arg.output.open('x', encoding='utf-8') as stream:
            stream.write(body + '\n')
        print('LAMP_MARK_OK', arg.output, 'shadow gap mm', round(result['shadow_gap_mm'], 3))
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
