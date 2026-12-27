"""Read landmarks from linear 8/16-bit coverage masks. No camera fitting or aesthetic score.
Run with Python 3.10+, NumPy and OpenCV. No renderer or network required.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import cv2
import numpy as np


def check(test, message):
    if not test:
        raise ValueError(message)


def numbers(a, n):
    return isinstance(a, list) and len(a) == n and all(type(u) in (int, float) and math.isfinite(u) for u in a)


def safe_png(path):
    check(path.suffix.lower() == '.png', f'expected a grayscale coverage PNG: {path}')
    src = path.read_bytes()
    check(src[:8] == b'\x89PNG\r\n\x1a\n' and len(src) > 26 and src[25] == 0, f'expected grayscale PNG: {path}')
    pic = cv2.imdecode(np.frombuffer(src, np.uint8), cv2.IMREAD_UNCHANGED)
    check(pic is not None and pic.ndim == 2 and pic.dtype in (np.uint8, np.uint16), f'bad mask: {path}')
    return pic, hashlib.sha256(src).hexdigest()


def measure(pic, size, item, threshold):
    """The reference gate spans [0,w] x [0,h], pixel centres are n+.5."""
    rw, rh = size
    h, w = pic.shape
    check(rw*h == rh*w, 'aspect mismatch, verify crop and pixel aspect')
    name = item['name']
    rect = item['roi']
    check(numbers(rect, 4), f'{name}: expected reference-pixel region')
    x0, y0, x1, y1 = rect
    check(0 <= x0 < x1 <= rw and 0 <= y0 < y1 <= rh, f'{name}: region outside frame')
    scale = w / rw
    u, v, r, d = [math.ceil(q*scale - .5) for q in rect]
    check(r > u and d > v, f'{name}: empty region at this resolution')
    check(type(threshold) in (float, int) and 0 < threshold < 1, 'coverage threshold must be between 0 and 1')
    cut = round(threshold * np.iinfo(pic.dtype).max)
    mask = np.uint8(pic[v:d, u:r] > cut)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    axes = set(map(int, np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]])))
    axes.discard(0)
    mode = item.get('border', 'warn')
    check(mode in ('warn', 'drop'), f'{name}: invalid border policy')
    limit = item.get('min_area_px', 1)
    check(type(limit) is int and limit >= 1, 'min_area_px must be a positive integer')
    parts = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= limit and not (mode == 'drop' and i in axes)]
    check(parts, f'{name}: no usable component. Check bounds, coverage and mask assignment')
    policy = item.get('components', 'all')
    check(policy in ('all', 'largest'), f'{name}: unknown component policy')
    found = len(parts)
    if policy == 'largest':
        parts = [max(parts, key=lambda i: stats[i, cv2.CC_STAT_AREA])]
    active = np.zeros(n, dtype=bool)
    active[parts] = True
    y, x = np.nonzero(active[labels])
    method = item['method']
    band = item.get('band_px', 1)
    check(type(band) is int and band > 0, 'band_px must be a positive integer')
    if method == 'centroid':
        cx, cy = x.mean(), y.mean()
    elif method == 'top':
        cy = y.min()
        cx = x[y < cy + band].mean()
    elif method == 'bottom':
        cy = y.max()
        cx = x[y > cy - band].mean()
    elif method == 'left':
        cx = x.min()
        cy = y[x < cx + band].mean()
    elif method == 'right':
        cx = x.max()
        cy = y[x > cx - band].mean()
    else:
        raise ValueError(f'{name}: method must be centroid, top, bottom, left or right')
    notes = []
    if axes.intersection(parts):
        notes.append('kept_component_touches_boundary')
    if found > 1:
        notes.append('check_component_selection')
    if mode == 'drop' and axes:
        notes.append('verify_discarded_boundary_components')
    return dict(measured=[(float(cx)+u+.5)/scale, (float(cy)+v+.5)/scale],
                selected=len(parts), available=found, total=n-1, touching=len(axes),
                selected_pixels=int(len(y)), cut_code=cut, review=notes,
                span=[int(x.max()-x.min())/scale, int(y.max()-y.min())/scale])


def brief(rows):
    if not rows:
        return None
    return dict(count=len(rows), median_error_px=statistics.median(e['error_px'] for e in rows),
                max_error_px=max(e['error_px'] for e in rows),
                median_shift_px=[statistics.median(e['shift_px'][i] for e in rows) for i in (0, 1)])


def run(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    data = json.loads(raw.decode('utf-8-sig'))
    size = data['size']
    check(numbers(size, 2) and all(type(q) is int and q > 0 for q in size), 'invalid reference size')
    v1 = data['marks']
    check(isinstance(v1, list) and v1, 'empty marks list')
    names = set()
    v4 = {}
    for i, item in enumerate(v1):
        name = item['name']
        check(isinstance(name, str) and name.strip() and name not in names, 'duplicate or blank landmark')
        names.add(name)
        check(item['role'] in ('fit', 'check'), f'{name}: specify fit or check')
        ref = item['reference']
        check(numbers(ref, 2) and all(0 <= x <= b for x, b in zip(ref, size)), f'{name}: invalid reference')
        f = Path(item['mask'])
        check(not str(f).startswith(('//', '\\\\')) and '://' not in str(f), 'use local files')
        v4.setdefault((path.parent / f).resolve(), []).append((i, item))
    v2 = []
    rows = [None] * len(v1)
    for file, v7 in v4.items():
        pic, digest = safe_png(file)
        shape = list(pic.shape[::-1])
        if v2:
            check(shape == v2[0]['size'], 'different native mask sizes')
        v2.append(dict(mask=v7[0][1]['mask'], sha256=digest, bits=pic.itemsize*8, size=shape))
        for i, item in v7:
            th = item.get('threshold', data.get('threshold', .25))
            record = measure(pic, size, item, th)
            v6 = [float(a-b) for a, b in zip(record['measured'], item['reference'])]
            row = dict(item=item, threshold=th, shift_px=v6, error_px=math.hypot(*v6), **record)
            if 'reference_span_x' in item:
                v5 = item['reference_span_x']
                check(type(v5) in (int, float) and 0 < v5 <= size[0], 'invalid reference horizontal span')
                row['width_delta_pct'] = 100 * (record['span'][0] / v5 - 1)
            v3 = []
            for v0 in data.get('probe_thresholds', []):
                check(type(v0) in (float, int) and 0 < v0 < 1, 'invalid alternate threshold')
                try:
                    alt = measure(pic, size, item, v0)
                    v3.append(dict(threshold=v0, displacement_px=math.dist(alt['measured'], record['measured']),
                                       selected=alt['selected'], available=alt['available'], span=alt['span']))
                except ValueError as exc:
                    v3.append(dict(threshold=v0, failed=str(exc)))
                    row['review'].append('alternate_measurement_failed')
            row['sensitivity'] = v3
            rows[i] = row
        del pic
    return dict(reference_size=size, recipe_sha256=hashlib.sha256(raw).hexdigest(),
                unit='Reference pixels, top-left origin, right and down positive. Marks are geometric comparisons only.',
                masks=v2, summary={k: brief([a for a in rows if a['item']['role']==k]) for k in ('fit', 'check')},
                marks=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('recipe', type=Path)
    p.add_argument('report', type=Path)
    a = p.parse_args()
    if a.report.exists():
        p.error('choose a new report path')
    v0 = run(a.recipe)
    text = json.dumps(v0, ensure_ascii=False, allow_nan=False, indent=2)
    with a.report.open('x', encoding='utf8') as f:
        f.write(text + '\n')
    print(json.dumps(v0['summary'], ensure_ascii=False))


if __name__ == '__main__':
    main()
