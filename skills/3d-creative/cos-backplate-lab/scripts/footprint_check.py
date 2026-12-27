"""Check actual ground coverage, height spread and sight line on a grid of standing points.
Inputs: matching full-frame ground mask, axial Z EXR (metres), and a rectilinear metric camera JSON.
No resampling of a beauty frame. The CSV is a sparse lookup, not a collision or pose solver.
"""
import argparse,csv,json,math,hashlib
from pathlib import Path
import OpenEXR,numpy as np,cv2

def require(v,desc):
    if not v:raise ValueError(desc)
def digest(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def floor_samples(cam,z,mask,step=12,radius=.215,rise=.026,height=1.7,threshold=.86,top=0,far=60.,require_head=False):
    w,h=cam['size']
    require(z.shape==mask.shape==(h,w),'Match full camera, Z and ground mask sizes.')
    require(cam.get('type','PERSP') in ('PERSP','perspective'),'Expected rectilinear perspective camera')
    require(isinstance(step,int)and step>=1 and 0<radius<5. and .0<=rise<.5 and 0<=top<h,'Check spacing and clearance in metres')
    require(.1<height<6 and 0<threshold<=1 and far>0 and math.isfinite(far),'Check height, mask threshold or far limit')
    focal=w*float(cam['focal_mm'])/float(cam['sensor_mm'])
    require(0<focal<1.e8,'Check lens and effective horizontal gate')
    mid=np.asarray(cam.get('center_px',[w/2,h/2]),float)
    p0=np.asarray(cam['position_m'],dtype=float)
    mat=np.array([cam[k]for k in ('right','up','forward')],dtype='d')
    require(mat.shape==(3,3)and p0.shape==(3,)and np.isfinite(p0).all() and mid.shape==(2,) and np.isfinite(mid).all()and abs(mat@mat.T-np.eye(3)).max()<.0001,'Expected orthonormal metric camera, +Z up in world')
    require(mask.dtype in (np.uint16,np.uint8),'Use an integer grayscale mask')
    base=mask>=np.iinfo(mask.dtype).max*threshold
    def ray(x,y):
        return np.column_stack(((x-mid[0])/focal,(mid[1]-y)/focal,np.ones(np.shape(x))))@mat
    def project(p):
        v=(p-p0)@mat.T;depth=v[:,2]
        x=mid[0]+v[:,0]*focal/np.maximum(depth,.00001)
        y=mid[1]-v[:,1]*focal/np.maximum(depth,.00001)
        return x,y,depth
    def fetch(uv):
        x,y,f=uv
        seen=(f>0)&(x>=0)&(x<w)&(y>=0)&(y<h)
        i=x.clip(0,w-1).astype('i');j=y.clip(0,h-1).astype('i')
        d=z[j,i].astype('d')
        return seen,i,j,d
    j,i=np.nonzero(base[top::step,::step])
    i*=step;j=j*step+top
    dep=z[j,i].astype('d')
    good=np.isfinite(dep)&(dep>0)&(dep<=far)
    x=i[good]+.5;y=j[good]+.5;dep=dep[good]
    p=p0+ray(x,y)*dep[:,None]
    if not len(p):return np.empty((0,13),dtype='d')
    valid=np.ones(len(dep),bool)
    lo=p[:,2].copy();hi=lo.copy()
    # Two rings. Check the nearest visible surface at the projected location of each sample.
    for scale,n in ((1.,16),(.5,8)):
        for angle in 2*np.pi*np.arange(n)/n:
            pt=p+radius*scale*np.array([math.cos(angle),math.sin(angle),0.])
            uv=project(pt)
            visible,ii,jj,d=fetch(uv)
            valid&=visible&base[jj,ii]&np.isfinite(d)&(d>0)
            # A foreground blocker cannot supply the intended support at a very different distance.
            valid&=(np.abs(uv[2]-d)<=np.maximum(radius*1.7,.18))
            zz=p0[2]+ray(ii+.5,jj+.5)[:,2]*d
            lo=np.minimum(lo,zz);hi=np.maximum(hi,zz)
    valid&=(hi-lo<=rise)
    # Clear per sample on the centre line only. A full silhouette needs a separate test.
    clear=np.ones(len(dep),bool)
    frame=np.ones(len(dep),bool)
    for delta in height*np.array([.08,.25,.5,.75,.94,1.]):
        head=project(p+[0.,0.,delta])
        v,_,__,d=fetch(head)
        frame&=v
        clear&=(~v)|((d>head[2]-.025)&(~np.isnan(d)))
    valid&=clear
    if require_head:valid&=frame
    u,b,f=head
    out=np.column_stack((x,y,dep,p,hi-lo,u,b,y-b,frame,clear,f))
    return out[valid]
def load(camfile,depth,matte,channel):
    obj=json.loads(camfile.read_text(encoding='utf-8-sig'))
    cam=obj.get('camera',obj)
    pic=cv2.imdecode(np.fromfile(matte,np.uint8),cv2.IMREAD_UNCHANGED)
    require(pic is not None and pic.ndim==2,'Ground mask must be a single gray image.')
    doc=OpenEXR.File(str(depth),separate_channels=True)
    v1=[q for q in doc.parts if channel in q.channels]
    require(len(v1)==1,'Choose a unique axial depth channel in the EXR')
    v0=v1[0]
    win=v0.header['dataWindow']
    require(np.array_equal(win,v0.header['displayWindow'])and np.all(np.asarray(win[0])==0),'Use full, zero-based camera gate')
    z=v0.channels[channel].pixels
    return cam,z,pic
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ['camera','depth','mask','output']:ap.add_argument(name,type=Path)
    ap.add_argument('--channel',required=True)
    ap.add_argument('--step',type=int,default=12)
    ap.add_argument('--radius',type=float,default=.215)
    ap.add_argument('--rise',type=float,default=.026)
    ap.add_argument('--height',type=float,default=1.70)
    ap.add_argument('--threshold',type=float,default=.86)
    ap.add_argument('--top',type=int,default=0)
    ap.add_argument('--far',type=float,default=60.)
    ap.add_argument('--require-head',action='store_true')
    a=ap.parse_args();report=a.output.with_suffix('.json')
    require(a.output.suffix.lower()=='.csv'and not a.output.exists()and not report.exists(),'Provide fresh output.csv and .json paths')
    cam,z,mask=load(a.camera,a.depth,a.mask,a.channel)
    opts={k:v for k,v in vars(a).items() if k not in ['camera','mask','depth','channel','output']}
    out=floor_samples(cam,z,mask,**opts)
    require(len(out)>0,'No candidate survived. Check the mask, pitch, gate, clipping and depth units.')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8-sig',newline='')as fp:
        wr=csv.writer(fp);wr.writerow('x_px y_px axial_m x_m y_m z_m footprint_delta_m crown_x crown_y height_px in_frame clear_axis crown_axial_m'.split())
        wr.writerows(np.round(out,6))
    data=dict(candidates=len(out),in_frame=int(out[:,10].sum()),camera=cam,settings=opts,z_channel=a.channel,source_sha={name:digest(getattr(a,name))for name in ['camera','depth','mask']},csv_sha=digest(a.output),limitations='Samples foot centre plus 24 ground points in two rings. Centre sightline sampled at six heights. Axial Z and metric world up Z required. Air, skirts, inclines, shoe shape, motion and gaps between samples require visual review.')
    with report.open('x',encoding='utf8')as fp:json.dump(data,fp,ensure_ascii=False,indent=2)
    print('CHECKED',len(out),'stations',data['in_frame'],'on frame')
if __name__=='__main__':main()
