"""Measure a known self-emitting chart through a scene-linear EXR pipeline.

Each entry specifies a centre in zero-based pixels from the top left and a
nonnegative scene-linear RGB target. Give the ACTUAL signed exposure offset
applied in the renderer. This reads a diagnostic frame and writes a report;
it does not transform a beauty frame or prescribe a physical light level.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys
from pathlib import Path

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for buf in iter(lambda:f.read(1024*1024),b''):h.update(buf)
    return h.hexdigest()

def measure_array(rgb,spec,bias_ev,*,radius=12,relative=.015,dark_floor=.03,dark_absolute=.00025):
    import numpy as np
    def require(test,msg):
        if not test:raise ValueError(msg)
    require(math.isfinite(bias_ev) and -64<=bias_ev<=64,'invalid constant exposure bias in stops')
    require(isinstance(radius,int) and radius>=0,'radius must be a nonnegative integer')
    require(0<relative<1 and math.isfinite(dark_absolute)and dark_absolute>0 and math.isfinite(dark_floor)and dark_floor>0,'invalid tolerances')
    require(rgb.ndim==3 and rgb.shape[2]==3,'expected RGB, not packed EXR channels')
    h,w=rgb.shape[:2]
    require(spec['size']==[w,h],'expected full-frame size in width, height order')
    samples=spec['patches'];require(len(samples)>=4,'use at least four non-overlapping patches')
    undo=2.**(-bias_ev);rows=[];grey=[];rects=[]
    for i,item in enumerate(samples):
        x,y=item['pixel']
        require(type(x)is int and type(y)is int and radius<=x<w-radius and radius<=y<h-radius,'patch '+str(i)+' outside the image')
        require(all(abs(x-u)>2*radius or abs(y-v)>2*radius for u,v in rects),'overlapping patches')
        rects.append((x,y))
        target=np.asarray(item['expected'],dtype=np.float64)
        require(target.shape==(3,)and np.isfinite(target).all()and (target>=0).all(),'invalid target')
        crop=rgb[y-radius:y+radius+1,x-radius:x+radius+1,:].reshape(-1,3).astype('d')
        require(np.isfinite(crop).all(),'unexpected nonfinite value')
        med=np.median(crop,axis=0);restored=med*undo
        diff=np.abs(restored-target)
        span=(np.percentile(crop,95,axis=0)-np.percentile(crop,5,axis=0))*undo
        limits=np.where(target>=dark_floor,target*relative,dark_absolute)
        good=bool((diff<=limits).all() and (span<=limits*2.).all())
        ev=[float(math.log2(a/b))if a>0 and b>0 else None for a,b in zip(restored,target)]
        row=dict(number=i+1,pixel=[x,y],expected=target.tolist(),measured=med.tolist(),restored=restored.tolist(),
                 absolute_error=diff.tolist(),delta_stops=ev,span_05_95=span.tolist(),tolerance=limits.tolist(),accepted=good)
        rows.append(row)
        if target.max()>0 and target.max()==target.min():grey.append((float(target[0]),i+1,restored))
    grey.sort(key=lambda t:t[0])
    require(len(set(z[0]for z in grey))>=4,'include at least four distinct neutral levels')
    flagged=[]
    for (a,i,old),(b,j,new)in zip(grey,grey[1:]):
        if a<dark_floor or b/a<1.10:continue
        for channel in range(3):
            if new[channel]<=old[channel]*1.015:
                flagged.append(dict(channel='RGB'[channel],lower=i,upper=j))
    return dict(passed=all(t['accepted']for t in rows)and not flagged,size=[w,h],count=len(rows),
                applied_ev=bias_ev,recovery_gain=undo,radius=radius,relative_limit=relative,
                dark_below=dark_floor,dark_absolute_limit=dark_absolute,flat_pairs=flagged,patches=rows)

def measure(chart_path,frame_path,bias_ev,*,layer='',**kwargs):
    import numpy as np,OpenEXR
    spec=json.loads(Path(chart_path).read_text(encoding='utf-8-sig'))
    with OpenEXR.File(str(frame_path),separate_channels=True)as file:
        if len(file.parts)!=1:raise ValueError('provide a single-part chart EXR')
        header=file.header()
        if any(not np.array_equal(a,b)for a,b in zip(header['displayWindow'],header['dataWindow'])):
            raise ValueError('cropped chart, supply a full camera gate')
        names=[(layer+'.' if layer else '')+c for c in 'RGB'];channels=file.channels()
        if not all(n in channels for n in names):raise ValueError('select a single RGB group with --layer')
        rgb=np.stack([channels[n].pixels for n in names],axis=-1)
        v0=measure_array(rgb,spec,bias_ev,**kwargs)
    v0.update(layer=layer,chart_sha256=digest(chart_path),exr_sha256=digest(frame_path))
    return v0

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('chart',type=Path);p.add_argument('image',type=Path);p.add_argument('report',type=Path)
    p.add_argument('--bias-ev',type=float,required=True);p.add_argument('--layer',default='')
    p.add_argument('--radius',type=int,default=12);p.add_argument('--relative',type=float,default=.015)
    p.add_argument('--dark-floor',type=float,default=.03);p.add_argument('--dark-absolute',type=float,default=.00025)
    a=p.parse_args()
    v0=measure(a.chart,a.image,a.bias_ev,layer=a.layer,radius=a.radius,relative=a.relative,dark_floor=a.dark_floor,dark_absolute=a.dark_absolute)
    with a.report.open('x',encoding='utf8')as out:json.dump(v0,out,indent=2,ensure_ascii=False,allow_nan=False)
    print('checked',v0['count'],'flat',len(v0['flat_pairs']),'accepted',v0['passed'])
    return 0 if v0['passed']else 2
if __name__=='__main__':sys.exit(main())
