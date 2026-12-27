"""Match exposure from like-for-like neutral cards and estimate an ideal on-axis diffraction spot.
Takes two *_readings.json from meter_report.py, not image files. Does not alter images.
Uses only the Python standard library. See references/08-tools.md.
"""
from pathlib import Path
import argparse,hashlib,json,math
COEFF=(.2126,.7152,.0722)
def verify(expr,why):
    if not expr:raise ValueError(why)
def read(path):
    data=path.read_bytes()
    table=json.loads(data.decode('utf-8-sig'))
    dims=table['dimensions']
    verify(len(dims)==2 and all(isinstance(v,int)and v>0 for v in dims),'Invalid dimensions')
    chips=[]
    for item in table['cards']:
        refl,y=float(item['reflectance']),float(item['Y'])
        rgb=[float(v)for v in item['rgb']]
        verify(len(rgb)==3 and all(0<=v<1.e20 for v in rgb)and .0<refl<=1. and .0<y<1.e20,'Invalid chip')
        verify(math.isclose(y,sum(x*w for x,w in zip(rgb,COEFF)),rel_tol=5.e-5,abs_tol=1.e-7),'Use scene-linear Rec.709 Y')
        pos=[float(c)/w for c,w in zip(item['pixel'],dims,strict=True)]
        verify(all(0<v<1 for v in pos),'Chip off screen')
        chips.append(dict(reflectance=refl,Y=y,rgb=rgb,xy=pos))
    verify(len(chips)>=3 and len(set(t['reflectance']for t in chips))==len(chips),'Need distinct neutral chips')
    chips.sort(key=lambda t:t['reflectance'])
    gray=[i for i,c in enumerate(chips)if abs(c['reflectance']-.18)<1.e-6]
    verify(len(gray)==1,'One 18 percent chip is required')
    g=chips[gray[0]]
    verify(all(a['Y']<b['Y']for a,b in zip(chips,chips[1:])),'Nonmonotone chip luminance')
    errors=[math.log2((z['Y']/g['Y'])/(z['reflectance']/g['reflectance']))for z in chips]
    return dict(file=path.name,sha256=hashlib.sha256(data).hexdigest(),dimensions=dims,
                chips=chips,gray_Y=g['Y'],residuals_ev=errors,largest_abs_ev=max(map(abs,errors)))
def solve(ref,other,view_ev,width,gate,stop,tolerance=.12):
    verify(0<width<=100000 and 0<gate<=1000 and .1<stop<512,'Check render width, horizontal sensor gate and f-number')
    verify(-40<=view_ev<=40 and 0<tolerance<2,'Check exposure or tolerance')
    a,b=read(ref),read(other)
    aw,ah=a['dimensions'];bw,bh=b['dimensions']
    verify(abs(aw/ah-bw/bh)<.002,'Mismatched aspect ratio')
    for x,y in zip(a['chips'],b['chips'],strict=True):
        verify(abs(x['reflectance']-y['reflectance'])<1.e-6,'Different patch set')
        verify(math.dist(x['xy'],y['xy'])<max(.0015,2./min(ah,bh)),'Check card alignment')
    pitch=gate*1000./width
    goal=a['gray_Y']*2.**view_ev
    v0=math.log2(goal/b['gray_Y'])
    ok=max(a['largest_abs_ev'],b['largest_abs_ev'])<=tolerance
    return dict(reference=a,other=b,reference_ev=view_ev,target_gray_Y=goal,
        proposed_other_ev=v0 if ok else None,linearity_tolerance_ev=tolerance,neutral_response_within_limit=ok,
        instructions=('Use one scalar 2**EV on each whole RGB triplet, preserving lighting hue.' if ok else 'Check shadows, exposure, color transforms and sampled coordinates before proposing an EV.'),
        optical_sampling=dict(width_px=width,gate_mm=gate,f_number=stop,pitch_um=pitch,
             first_dark_diameter_px_at_nm={str(n):2.43933978*n*.001*stop/pitch for n in (615,550,465)}),
        note='Relative comparison of like-lit, identically posed targets only. A passed consistency check cannot establish correct lens calibration. Diameters are for an ideal circular aperture at infinity, not geometric defocus.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',type=Path)
    p.add_argument('other',type=Path)
    p.add_argument('--reference-ev',type=float,required=True)
    p.add_argument('--width',type=int,required=True)
    p.add_argument('--gate-mm',type=float,required=True)
    p.add_argument('--f-number',type=float,required=True)
    p.add_argument('--tolerance-ev',type=float,default=.12)
    p.add_argument('--out',type=Path)
    opt=p.parse_args()
    result=solve(opt.reference,opt.other,opt.reference_ev,opt.width,opt.gate_mm,opt.f_number,opt.tolerance_ev)
    text=json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)
    if opt.out:
        with opt.out.open('x',encoding='utf8')as f:f.write(text)
    else:print(text)
    if not result['neutral_response_within_limit']:raise SystemExit(2)
