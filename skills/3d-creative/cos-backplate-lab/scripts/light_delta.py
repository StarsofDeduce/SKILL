"""Read a fixed-gate lamp omission experiment. Does not modify images or prescribe a grade."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import runpy


def require(condition, text):
    if not condition:
        raise ValueError(text)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def response(a, off, b, margin=.05, repeat_limit=.12):
    """Average linear light before taking the ratio. Keep the repeat spread separately."""
    for y in (a, off, b):
        require(math.isfinite(y) and y > 0, "Expected positive finite Rec.709 Y")
    require(0 < margin <= repeat_limit <= 4, "Check the EV tolerance settings")
    mid = (a+b)*.5
    change = math.log2(mid/off)
    spread = abs(math.log2(a/b))
    # The full span of two repeat observations is used as a guard, not a confidence interval.
    low = math.log2(min(a,b)/off)
    high = math.log2(max(a,b)/off)
    if spread > repeat_limit:
        state = "repeat_unstable"
    elif low > margin:
        state = "brighter_with_light"
    elif high < -margin:
        state = "darker_with_light"
    else:
        state = "inconclusive"
    return dict(y=[a, off, b], change_ev=change, change_interval_ev=[low, high],
                repeat_spread_ev=spread, removed_fraction=(mid-off)/mid, state=state)


def read_series(folder, margin=.05, repeat_limit=.12):
    folder = Path(folder).resolve()
    def item(name):
        path = folder/name
        require(path.is_file() and not path.is_symlink() and path.resolve().parent == folder,
                "Expected a complete local series: "+name)
        return path
    infofile = item('series.json')
    manifest = load(infofile)
    require(manifest['schema']=='cos-light-1' and len(manifest['files'])==3, 'Invalid series')
    spec = item("station.json")
    require(digest(spec)==manifest['station_sha256'], 'Probe geometry changed')
    geometry = load(spec)
    for key in ('frame', 'camera'):
        require(manifest[key]==geometry[key], 'Inconsistent '+key)
    require([geometry['width'],geometry['height']]==manifest['resolution'], 'Inconsistent gate')
    require(geometry['target']=='diffuse', 'Use the diffuse probe on its own')
    frame_seed = manifest['files'][0]['seed']
    paths = []
    for record,(name,hidden,seed) in zip(manifest['files'],
        (('base.exr',False,frame_seed),('omit.exr',True,frame_seed),('repeat.exr',False,frame_seed+1)),strict=True):
        require(record['file']==name and record['hidden'] is hidden and record['seed']==seed,
                'Unexpected sample order or random seed')
        path = item(name)
        require(digest(path)==record['sha256'], 'EXR fingerprint mismatch: '+name)
        paths.append(path)
    meter = runpy.run_path(str(Path(__file__).with_name("meter_report.py")))["measure"]
    frames = [meter(spec,p) for p in paths]
    taps = ('face','left','right','sky','floor','upper_right')
    for table in frames:
        require(table['dimensions']==manifest['resolution'], 'Frame size changed')
        require(set(table['samples'])==set(taps), 'Missing probe locations')
    def compare(values):
        require(len({tuple(v['pixel']) for v in values})==1, 'Mismatched pixel')
        return dict(pixel=values[0]['pixel'], **response(*(v['Y'] for v in values),margin=margin,repeat_limit=repeat_limit))
    results = {t:compare([frame['samples'][t] for frame in frames]) for t in taps}
    cards = []
    for chips in zip(*(t['cards'] for t in frames), strict=True):
        require(len({c['reflectance'] for c in chips})==1,'Different reference surfaces')
        cards.append(dict(reflectance=chips[0]['reflectance'], **compare(chips)))
    brighter = [k for k,v in results.items() if v['state']=='brighter_with_light']
    most = max(brighter, key=lambda k:results[k]['change_ev']) if brighter else None
    return dict(schema='cos-response-1', series_sha256=digest(infofile), lamp=manifest['lamp'],
                camera=manifest['camera'], foot_m=geometry['foot_world_m'], height_m=geometry['height_m'],
                margin_ev=margin, repeat_limit_ev=repeat_limit, samples=results, cards=cards,
                largest_positive_sample=most, card_response_deviation=[x['max_abs_deviation'] for x in frames],
                units='Y is scene-linear Rec.709. Ordered as base, omission, repeat. EV increases when the lamp is present.',
                limits='The response includes transport and indirect light. The ball samples cover different normals. '
                       'Check occlusion, scene-linear color space, card response and images before using a conclusion.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory', type=Path)
    ap.add_argument('report', type=Path)
    ap.add_argument('--margin-ev',type=float,default=.05)
    ap.add_argument('--repeat-limit-ev',type=float,default=.12)
    args = ap.parse_args()
    if args.report.exists():
        ap.error('Use a fresh report path')
    report = read_series(args.directory,args.margin_ev,args.repeat_limit_ev)
    out = json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)
    args.report.parent.mkdir(exist_ok=True,parents=True)
    with args.report.open('x',encoding='utf8') as f:
        f.write(out+'\n')
    for key,row in report['samples'].items():
        print(f"{key:12} {row['change_ev']:+.3f} EV  repeat {row['repeat_spread_ev']:.3f} EV  {row['state']}")


if __name__=='__main__':
    main()
