"""Parallax check for two *parallel*, symmetric, horizontal camera translations.
Matches two real RGB renders and a centered, unwarped, full-gate depth EXR of the same scene.
Python 3.11+, OpenCV with SIFT, numpy and OpenEXR 3.x. No image or camera write.
"""
from pathlib import Path
import numpy as np,cv2,OpenEXR,hashlib,argparse,json,csv,math
def check(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def gray(p):
    pix=cv2.imdecode(np.fromfile(p,'u1'),cv2.IMREAD_UNCHANGED)
    check(pix is not None and pix.ndim==3 and pix.shape[2]>=3,'Provide an RGB proof')
    check(pix.dtype in (np.uint8,np.uint16),'Provide 8- or 16-bit RGB')
    g=cv2.cvtColor(pix[:,:,:3],cv2.COLOR_BGR2GRAY)
    return g if g.dtype==np.uint8 else np.rint(g/257.).astype('u1')
def centered(path,channel):
    frame=OpenEXR.File(str(path),separate_channels=True)
    sel=[p for p in frame.parts if channel in p.channels]
    check(len(sel)==1,'Select one unambiguous channel in the EXR')
    h=sel[0].header
    check(np.all(np.asarray(h['dataWindow'])==np.asarray(h['displayWindow']))and not np.any(h['dataWindow'][0]),'Depth crop or origin shift')
    check(abs(float(h.get('pixelAspectRatio',1.))-1.)<.00001,'Use square pixels')
    a=sel[0].channels[channel].pixels
    check(a.ndim==2 and a.dtype==np.float32,'Use a float32 depth channel')
    return a.copy()
def match(a,b):
    check(a.shape==b.shape,'Mismatched sizes')
    op=cv2.SIFT_create(nfeatures=8000,contrastThreshold=.016,edgeThreshold=14,sigma=1.6)
    features=[op.detectAndCompute(im,None)for im in (a,b)]
    check(min(len(k)for k,d in features)>1,'Not enough distinctive detail')
    def ratio(i,j):
        matches=cv2.BFMatcher(cv2.NORM_L2).knnMatch(features[i][1],features[j][1],k=2)
        return {u.queryIdx:u.trainIdx for u,v in matches if u.distance<.75*v.distance}
    lr,rl=ratio(0,1),ratio(1,0)
    pts=[[ *features[0][0][i].pt,*features[1][0][j].pt]for i,j in lr.items()if rl.get(j)==i]
    check(len(pts)>=12,'Not enough mutual ratio matches')
    return np.array(pts,dtype='d').reshape(-1,2,2)+.5
def sample(config):
    a,b=map(gray,[config.left,config.right])
    h,w=a.shape
    focal=config.focal_mm;gate=config.gate_mm;baseline=config.baseline_m
    check(.1<focal<1.e6 and .1<gate<1.e5 and 0<baseline<1.e6,'Invalid lens or baseline')
    check(0.<config.min_z<config.max_z<1.e10 and 1<=config.radius<=24 and config.depth_scale>0. and math.isfinite(config.depth_scale),'Check depth sampling')
    p=match(a,b)
    depth=centered(config.depth,config.channel)
    zh,zw=depth.shape;fx=focal*w/gate
    check(abs(w/float(h)-zw/float(zh))<.001,'Projection aspect ratio differs')
    xy=p.mean(axis=1)*np.array([zw/w,zh/h])
    x,y=xy.astype('i').T;dx,dy=(p[:,0]-p[:,1]).T
    axis=np.arange(-config.radius,config.radius+1)
    xs=np.clip(x[:,None]+axis,0,zw-1)
    ys=np.clip(y[:,None]+axis,0,zh-1)
    grid=depth[ys[:,:,None],xs[:,None,:]].astype('d')*config.depth_scale
    if config.distance=='range':
        # Convert camera ray lengths to signed-forward distances for centered perspective.
        grid/=np.sqrt(1.+(((xs[:,None,:]+.5-zw*.5)**2+(ys[:,:,None]+.5-zh*.5)**2)/(focal*zw/gate)**2))
    grid[~np.isfinite(grid)]=np.nan
    with np.errstate(invalid='ignore',divide='ignore'):
        mn,md,mx=np.percentile(grid,[5,50,95],axis=(1,2))
        pred=fx*baseline/md
        err=abs(dx-pred)
    good=(md>config.min_z)&(md<config.max_z)&np.isfinite(md)
    solid=good&(abs(dy)<=1.)&((mx-mn)<.04*md)
    def summary(mask):
        if not mask.any():return None
        return dict(n=int(mask.sum()),abs_dx_error_px_p50p90p95=np.percentile(err[mask],[50,90,95]).tolist(),
                    frac_above_2=float((err[mask]>2.).mean()),median_measured_px=float(np.median(dx[mask])),
                    median_expected_px=float(np.median(pred[mask])),median_z_m=float(np.median(md[mask])))
    results=dict(inputs={k:dict(name=v.name,sha256=digest(v))for k,v in [('left',config.left),('right',config.right),('center_depth',config.depth)]},
       image_px=[w,h],depth_px=[zw,zh],frame_lens_gate_mm=[focal,gate],fx_px=fx,baseline_m=baseline,
       sample_radius=int(config.radius),axial_range_m=[config.min_z,config.max_z],distance=config.distance,depth_scale=config.depth_scale,
       matches=len(p),all_with_depth=summary(good),stable=summary(solid),median_abs_dy_px=float(np.median(abs(dy))),
       warning='Does not filter on measured horizontal errors. The stable subset excludes discontinuous depth, invalid Z and large vertical disparity. Repeated textures, occlusion and sub-pixel disparity can bias any group. Inspect original files before drawing conclusions.')
    if config.tracks:
        with config.tracks.open('x',encoding='utf-8-sig',newline='')as f:
            wr=csv.writer(f);wr.writerow('left_x left_y right_x right_y low_Z median_Z high_Z disparity_px dy_px predicted_px abs_error_px usable'.split())
            for i,pt in enumerate(p):
                wr.writerow([*pt.flatten(),mn[i],md[i],mx[i],dx[i],dy[i],pred[i]if good[i]else'',err[i]if good[i]else'',int(solid[i])])
    return results
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('left','right','depth'):parser.add_argument(field,type=Path)
    for key in ('focal-mm','gate-mm','baseline-m'):parser.add_argument('--'+key,type=float,required=True)
    parser.add_argument('--channel',default='ViewLayer.Depth.Z')
    parser.add_argument('--distance',choices=['axial','range'],required=True)
    parser.add_argument('--depth-scale',type=float,default=1.)
    parser.add_argument('--min-z',type=float,default=.1)
    parser.add_argument('--max-z',type=float,default=50000.)
    parser.add_argument('--radius',type=int,default=6)
    parser.add_argument('--tracks',type=Path);parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    check(not(args.out and args.out.exists())and not(args.tracks and args.tracks.exists()),'Use fresh output paths')
    check(not args.out or not args.tracks or args.out.resolve()!=args.tracks.resolve(),'Use separate files')
    result=sample(args)
    content=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)
    if args.out:
        with args.out.open('x',encoding='utf8')as fp:fp.write(content)
    else:print(content)
    if not result['stable'] or result['stable']['n']<12:raise SystemExit(2)
