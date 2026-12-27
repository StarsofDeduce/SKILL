"""Compare same-view 8- or 16-bit RGB PNGs from independent render seeds.

Use the same display transform and exposure, filtered layers, sampling settings
and denoiser. This is a repeatability check, not an estimator of ground truth.
"""
from pathlib import Path
import hashlib,json,argparse
import cv2,numpy as np
def load_rgb(path):
    raw=np.fromfile(str(path),dtype=np.uint8)
    if raw[:8].tobytes()!=b'\x89PNG\r\n\x1a\n' or len(raw)<33 or raw[25]!=2:
        raise ValueError('Use truecolour RGB PNG without alpha or palette')
    img=cv2.imdecode(raw,cv2.IMREAD_UNCHANGED)
    if img is None or img.ndim!=3 or img.shape[-1]!=3 or img.dtype not in [np.uint16,np.uint8]:
        raise ValueError('Use readable 8- or 16-bit RGB PNGs')
    return img,dict(name=Path(path).name,sha256=hashlib.sha256(raw).hexdigest())
def compare(a,b,box=None):
    x,first=load_rgb(a)
    y,second=load_rgb(b)
    if x.shape!=y.shape or x.dtype!=y.dtype:raise ValueError('Canvas and bit depth must agree')
    h,w,ch=x.shape;peak=int(np.iinfo(x.dtype).max)
    x0,y0,x1,y1=box if box is not None else (0,0,w,h)
    if not (0<=x0<x1<=w and 0<=y0<y1<=h):raise ValueError('Box exceeds canvas or has no area')
    hist=np.zeros(3*peak+1,np.int64)
    diff_sum=np.zeros(3,np.uint64)
    for start in range(y0,y1,256):
        window=np.s_[start:min(y1,start+256),x0:x1]
        d=cv2.absdiff(x[window],y[window])
        diff_sum+=d.sum(axis=(0,1),dtype=np.uint64)
        hist+=np.bincount(d.sum(axis=2,dtype=np.int32).ravel(),minlength=len(hist))
    n=(x1-x0)*(y1-y0)
    assert n==hist.sum()
    cdf=hist.cumsum()
    def quantile(t):
        pos=(n-1)*t
        lo=int(pos);frac=pos-lo
        l,h=np.searchsorted(cdf,[lo,min(n-1,lo+1)],side='right')
        return round(float((l+frac*(h-l))*255/(peak*3)),6)
    return dict(files=[first,second],box_xyxy=[x0,y0,x1,y1],canvas=[w,h],depth=8*x.itemsize,pixels=n,
        mean8=round(float(diff_sum.sum())*255/(peak*3*n),6),
        rgb_mean8=[round(float(z)*255/(peak*n),6) for z in diff_sum[::-1]],
        abs_per_pixel_mean8_percentiles={str(q):quantile(q/100.) for q in (50,90,95,99,100)},
        exact_pixels=int(hist[0]),different_pixels=int(n-hist[0]),all_equal=bool(hist[0]==n),
        note='比较显示图码值。每像素先取三个通道绝对差的平均值，按 0 至 255 等比例表示。区域左上角计入，右下角不计入。文件不能证明种子、曝光和相机相同，另查渲染记录。结果只描述两张图的差异。')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('first',type=Path);p.add_argument('second',type=Path)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--box',nargs=4,type=int,metavar=('X0','Y0','X1','Y1'))
    args=p.parse_args()
    if args.out.exists():raise FileExistsError('Use a fresh report name')
    v0=compare(args.first,args.second,args.box)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x',encoding='utf8')as f:json.dump(v0,f,ensure_ascii=False,indent=2)
    print('RGB8-scale mean, p95',v0['mean8'],v0['abs_per_pixel_mean8_percentiles']['95'])
if __name__=='__main__':main()
