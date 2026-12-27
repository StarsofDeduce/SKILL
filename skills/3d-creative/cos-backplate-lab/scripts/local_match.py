"""Compare visible detail in two original, equally framed RGB proof crops. No pixel shifts are fitted before feature matching.
Requires Python with numpy and OpenCV SIFT. Reports mutual, ratio-filtered matches. This does not grade realism.
"""
from pathlib import Path
import numpy as np,cv2,json,sys,argparse
def pixels(file):
 q=cv2.imdecode(np.fromfile(file,dtype='u1'),cv2.IMREAD_UNCHANGED)
 if q is None or q.dtype not in [np.uint16,np.uint8]or len(q.shape)!=3 or q.shape[2]<3:raise ValueError('Need a readable 8- or 16-bit RGB image')
 x=cv2.cvtColor(q[:,:,:3],cv2.COLOR_BGR2GRAY)
 return x if x.dtype==np.uint8 else np.rint(x/257.).astype('u1')
def correspond(a,b,min_count=12):
 if a.shape!=b.shape:raise ValueError('Image sizes differ')
 if a.size>30000000:raise ValueError('Use matching native detail crops under 30 MP')
 sift=cv2.SIFT_create(nfeatures=2600,contrastThreshold=.015,edgeThreshold=12,sigma=1.6)
 entries=[]
 for source in (a,b):
  v=cv2.createCLAHE(clipLimit=2.0,tileGridSize=(8,8)).apply(source)
  kp,di=sift.detectAndCompute(v,None)
  if di is not None:di=np.sqrt(di/(1.e-6+np.sum(di,axis=1,keepdims=True)))
  entries.append((kp,di))
 counts=[len(q[0])for q in entries]
 def fail(n):
  return dict(features=counts,reliable=False,pairs=n,note='Not enough distinctive matches for a robust estimate. Review the crop manually.')
 if min(counts)<2:return fail(0)
 def match(one,two):
  knn=cv2.BFMatcher(cv2.NORM_L2).knnMatch(one[1],two[1],k=2)
  return {i.queryIdx:i.trainIdx for i,j in knn if i.distance<.74*j.distance}
 ab=match(*entries)
 ba=match(*entries[::-1])
 points=[];seen=set()
 for i,j in ab.items():
  if ba.get(j)!=i:continue
  left=entries[0][0][i].pt
  right=entries[1][0][j].pt
  token=tuple(round(t)for t in left)
  if token in seen:continue
  seen.add(token);points.append([*left,*right])
 n=len(points)
 if n<min_count:return fail(n)
 z=np.asarray(points)
 diff=z[:,2:]-z[:,:2]
 med=np.median(diff,axis=0)
 raw=np.linalg.norm(diff,axis=1)
 cuts=np.percentile(raw,[10,50,80,90])
 return dict(features=counts,reliable=True,pairs=n,median_xy=np.round(med,4).tolist(),delta_px_10_50_80_90=np.round(cuts,4).tolist(),mean_of_smallest_80pct=round(float(np.sort(raw)[:round(.8*n)].mean()),4),beyond_5px=int((raw>5).sum()),locations=np.round(z,3).tolist())
def compare(left,right):
 a,b=map(pixels,[left,right])
 d=correspond(a,b)
 return dict(source=Path(left).name,target=Path(right).name,width=a.shape[1],height=a.shape[0],details=d,note='From source to target. Pixel zero at top left. Mutual RootSIFT 0.74 ratio. Repeated textures, different lighting, blur and occlusion can yield outliers, especially in a weak region. No alignment or crop correction applied.')
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('source',type=Path);cli.add_argument('target',type=Path);cli.add_argument('--out',type=Path)
 args=cli.parse_args();data=compare(args.source,args.target)
 if args.out:
  with args.out.open('x',encoding='utf8') as stream:json.dump(data,stream,indent=2,ensure_ascii=False)
 data['details'].pop('locations',None)
 print(json.dumps(data,indent=2,ensure_ascii=False))
