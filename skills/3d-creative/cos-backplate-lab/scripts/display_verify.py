"""Check an opaque Blender multilayer EXR against a display-referred 16-bit PNG.

No pixel writes. Applies linear exposure, an optional OCIO Look, then a Display/View.
Assumes the PNG contains these display values with no further retouch or scaling.
Example usage is in references/08-tools.md.
"""
from pathlib import Path
import argparse,json,math,hashlib
def digest(p):
    with Path(p).open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def configure(config_path,view,look,display):
    import PyOpenColorIO as ocio
    cfg=ocio.Config.CreateFromFile(str(config_path))
    v1=cfg.getColorSpace('scene_linear')
    if not v1:raise ValueError('OCIO config needs a scene_linear role.')
    src=v1.getName()
    if display not in cfg.getDisplays()or view not in cfg.getViews(display):raise ValueError('Check your display and view settings.')
    v0=ocio.GroupTransform()
    if look:
        if cfg.getLook(look) is None:raise ValueError('Look missing from OCIO config.')
        t=ocio.LookTransform()
        t.setSrc(src);t.setDst(src);t.setLooks(look)
        v0.appendTransform(t)
    v=ocio.DisplayViewTransform()
    v.setSrc(src);v.setDisplay(display);v.setView(view)
    v0.appendTransform(v)
    return cfg.getProcessor(v0).getDefaultCPUProcessor(),src
def compare(exr,png,config,view,look,display,exposure,source,limit):
    import cv2,OpenEXR,numpy as np,PyOpenColorIO as ocio
    if not math.isfinite(exposure) or abs(exposure)>40:raise ValueError('Check EV value in stops.')
    if limit<0 or limit>65535:raise ValueError('Maximum absolute error must fit a 16-bit integer.')
    if png.suffix.lower()!='.png' or exr.suffix.lower()!='.exr':raise ValueError('Expected EXR then PNG.')
    proc,space=configure(config,view,look,display)
    im=cv2.imdecode(np.fromfile(str(png),dtype='uint8'),cv2.IMREAD_UNCHANGED)
    if im is None or im.dtype!=np.uint16 or im.ndim!=3 or im.shape[2]!=3:raise ValueError('Use 16-bit opaque RGB PNG.')
    img=im[:,:,::-1]
    f=OpenEXR.File(str(exr),separate_channels=True)
    candidates=[p for p in f.parts if p.name()==source]
    if len(candidates)!=1:raise ValueError('Need exactly one named EXR part.')
    part=candidates[0]
    if part.header['displayWindow'][0].tolist()!=[0,0]:raise ValueError('A shifted display window needs explicit alignment.')
    if not all(np.array_equal(a,b)for a,b in zip(part.header['dataWindow'],part.header['displayWindow'])):raise ValueError('Data window is not full display window.')
    def chan(name):return part.channels[source+'.'+name].pixels
    if source+'.A'in part.channels:
        alpha=chan('A')
        if not(0.99999<=np.min(alpha)and np.max(alpha)<=1.00001):raise ValueError('Alpha present. Composite against the correct background before comparing.')
    planes=[chan(c) for c in 'RGB']
    if any(a.shape!=img.shape[:2]or a.dtype!=np.float32 for a in planes):raise ValueError('Need full float RGB at identical dimensions.')
    hist=np.zeros(65536,dtype='i8')
    accum=np.zeros(3,dtype='i8')
    for start in range(0,len(img),80):
        span=slice(start,start+80)
        data=np.stack([p[span] for p in planes],axis=-1)
        if not np.isfinite(data).all():raise ValueError('Non-finite source.')
        data*=np.float32(2**exposure)
        proc.applyRGB(data)
        if not np.isfinite(data).all():raise ValueError('Non-finite OCIO output.')
        delta=np.abs(img[span].astype('i4')-np.rint(np.clip(data,0,1)*np.float32(65535.)).astype('i4'))
        hist+=np.bincount(delta.reshape(-1),minlength=65536)
        accum+=np.sum(delta,axis=(0,1),dtype='i8')
    total=int(hist.sum())
    if total!=img.size:raise ValueError('Incomplete comparison.')
    mean=float(accum.sum()/total)
    cdf=np.cumsum(hist)
    quantiles={str(n):int(np.searchsorted(cdf,n/100*total)) for n in (50,90,99,99.99,100)}
    return dict(processor='OpenColorIO '+ocio.__version__,config_sha256=digest(config),space=space,source=source,
        look=[view,look,exposure],display=display,pixels=int(total//3),mean_absolute_error_code16=round(mean,6),
        mean_absolute_error_code8=round(mean/257,8),absolute_error_percentiles_code16=quantiles,
        rgb_abs_means_code16=[round(float(x/(total//3)),6) for x in accum],
        max_allowed_code16=limit,channels_outside_tolerance=int(hist[limit+1:].sum()),
        exr_sha256=digest(exr),png_sha256=digest(png),passed=quantiles['100']<=limit,
        note='比较线性 EXR 按指定 OCIO 变换后的 RGB 与 16 位 PNG 原始码值。8 位标度用作误差量级参考。结果不鉴别显示器、ICC 应用、白平衡或艺术质量。')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exr',type=Path);p.add_argument('png',type=Path);p.add_argument('report',type=Path)
    p.add_argument('--config',type=Path,required=True)
    p.add_argument('--source',default='Composite.Combined')
    p.add_argument('--view',required=True);p.add_argument('--display',required=True)
    p.add_argument('--look',default='');p.add_argument('--exposure',required=True,type=float)
    p.add_argument('--tolerance16',required=True,type=int,help='Maximum absolute error per channel in 16-bit code values.')
    a=p.parse_args()
    if a.report.exists():raise FileExistsError('Use a new report name.')
    meta=compare(a.exr,a.png,a.config,a.view,a.look,a.display,a.exposure,a.source,a.tolerance16)
    a.report.parent.mkdir(exist_ok=True,parents=True)
    with a.report.open('x',encoding='utf-8')as fp:json.dump(meta,fp,ensure_ascii=False,indent=2)
    print(meta['passed'],meta['pixels'],meta['absolute_error_percentiles_code16'],flush=True)
    return 0 if meta['passed']else 2
if __name__=='__main__':raise SystemExit(main())
