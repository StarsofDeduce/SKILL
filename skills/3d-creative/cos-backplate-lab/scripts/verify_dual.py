"""Local evidence check for a pair of rendered stills. No network, no image generation, no score."""
import argparse,hashlib,json,math,pathlib,struct,zlib,re
from pathlib import Path
def check(v,desc):
 if not v:raise ValueError(desc)
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def png(p):
 size=None;v0=0;idat=hashlib.sha256()
 with p.open('rb')as f:
  check(f.read(8)==bytes.fromhex('89504e470d0a1a0a'),f'{p.name}: expected PNG')
  while True:
   n,k=struct.unpack('>I4s',f.read(8))
   c=zlib.crc32(k)
   if k==b'IHDR':
    check(n==13 and not size,'Invalid IHDR')
    data=f.read(13);c=zlib.crc32(data,c);size=list(struct.unpack('>II',data[:8]));bits=data[8]
   else:
    if k==b'IDAT':v0+=n
    while n:
     b=f.read(min(n,262144));check(len(b)>0,'Truncated PNG')
     n-=len(b);c=zlib.crc32(b,c)
     if k==b'IDAT':idat.update(b)
   check(c&0xffffffff==struct.unpack('>I',f.read(4))[0],f'{p.name}: bad chunk CRC')
   if k==b'IEND':
    check(v0>0 and not f.read(1),'Invalid PNG end');return dict(size=size,bits=bits,payload_sha256=idat.hexdigest())
def read_exr(p):
 with p.open('rb')as f:
  check(f.read(4)==b'\x76\x2f\x31\x01','Invalid EXR magic');f.read(4)
  def key():
   b=b''
   for _ in range(256):
    v=f.read(1);check(v,'Truncated EXR header')
    if v==b'\x00':return b
    b+=v
   raise ValueError('Malformed EXR key')
  while True:
   field=key()
   if not field:break
   kind=key();n=struct.unpack('<I',f.read(4))[0]
   if field==b'dataWindow'and kind==b'box2i'and n==16:
    l,t,r,b=struct.unpack('<iiii',f.read(16));return [r-l+1,b-t+1]
   f.seek(n,1)
 raise ValueError('EXR dataWindow missing')
def project(cam,xyz):
 d=[float(x)-float(y) for x,y in zip(xyz,cam['position_m'],strict=True)]
 def dot(k):return sum(x*y for x,y in zip(cam[k],d,strict=True))
 w,h=cam['size'];denom=dot('forward');check(denom>0,'Landmark behind camera')
 s=w*cam['focal_mm']/(denom*cam['sensor_mm'])
 x,y=cam.get('center_px',[w/2,h/2])
 return [x+s*dot('right'),y-s*dot('up')]
def verify(manifest):
 m=json.loads(manifest.read_text(encoding='utf-8-sig'));root=manifest.resolve().parent
 def path(label,suffix):
  p=(root/m[label]).resolve()
  check(p.is_file()and p.stat().st_size>0 and p.suffix.lower()==suffix,label+' missing or wrong type')
  return p
 result={}
 for k,e in [('project_blender','.blend'),('project_ue','.uproject'),('level','.umap'),('sequence','.uasset'),('render_blender','.png'),('render_ue','.png'),('master_ue','.exr'),('log_ue','.log')]:
  p=path(k,e);s=sha(p)
  if k in m.get('expected_sha256',{}):check(s==m['expected_sha256'][k],'File changed '+k)
  result[k]=dict(name=p.name,bytes=p.stat().st_size,sha256=s)
  if e in ['.uasset','.umap','.blend']:
   with p.open('rb') as f:h=f.read(12)
   if e=='.blend':check(h.startswith((b'BLENDER',bytes.fromhex('28b52ffd'),bytes.fromhex('1f8b'))),'Unexpected Blender signature')
   else:check(h[:4] in [bytes.fromhex('c1832a9e'),bytes.fromhex('9e2a83c1')],'Unexpected uncooked UE package signature')
  if e=='.png':
   import print_density
   result[k].update(png(p),print=print_density.check(p))
  if e=='.exr':result[k]['size']=read_exr(p)
  if e=='.log':log=p.read_text(encoding='utf-8-sig',errors='replace')
  if e=='.uproject':
   doc=json.loads(p.read_text(encoding='utf-8-sig'))
   check(any(i['Name']=='MovieRenderPipeline'and i.get('Enabled')for i in doc.get('Plugins',[])),'Check MRQ plugin')
 check(result['render_blender']['sha256']!=result['render_ue']['sha256'],'Identical files. Need distinct renders.')
 check(result['render_blender']['payload_sha256']!=result['render_ue']['payload_sha256'],'Identical PNG image chunks. Need distinct renders.')
 for k in ['render_blender','render_ue','master_ue']:check(result[k]['size']==m['size'],k+' dimensions')
 size='x'.join(map(str,m['size']))
 check(size in log and 'LogMovieRenderPipeline:'in log,'Check MRQ output resolution')
 markers=m['markers']
 check(len(markers)>=2 and all(isinstance(q,str)and q.strip()for q in markers),'Add render completion and job markers')
 check('MoviePipeline' in log and 'Finished processing Camera Cut' in log,'Keep the MRQ shot completion record')
 for marker in markers:
  check(marker in log,'Missing render marker '+marker)
 for bad in ['missing usage flag','Failed to compile Material','SNOW JOB ERROR','PAIR JOB ERROR','LogMovieRenderPipeline: Error:','LogPython: Error:','Fatal error:']:
  check(bad not in log, 'Render log needs review '+bad)
 points=m['landmarks_m'];check(len(points)>=3,'Use at least three landmarks')
 cp=m['cameras'];check(len(cp)==2,'Need Blender and UE camera data')
 for c in cp:
  check(all(math.isfinite(c[k])and c[k]>0 for k in ('focal_mm','sensor_mm')),'Invalid focal length or sensor width')
  check(len(c['position_m'])==3,'Expected positions in common XYZ frame')
  for a,b in [('forward','up'),('right','up'),('forward','right')]:
   check(len(c[a])==3 and abs(sum(x*y for x,y in zip(c[a],c[b],strict=True)))<1.e-4,'Axes are not orthogonal')
  check(c['size']==m['size'],'Sensor fit and crop require review')
  for k in ['up','right','forward']:check(abs(math.hypot(*c[k])-1)<.0001,'Camera basis not normalized')
 projections=[[project(c,pt)for pt in points]for c in cp];err=[math.dist(a,b)for a,b in zip(*projections)]
 for a in projections:check(all(0<=p[0]<m['size'][0]and 0<=p[1]<m['size'][1]for p in a),'Use shared visible in-frame targets')
 x0,y0=projections[0][0];check(any(abs((x-x0)*(v-y0)-(y-y0)*(u-x0))>1.e-3 for x,y in projections[0]for u,v in projections[0]),'Collinear landmarks')
 check(all(math.isfinite(v)for v in err)and max(err)<=float(m['max_error_px']),'Camera projection differs')
 return dict(files=result,camera_check=dict(points=len(err),max_pixel_error=max(err),rms=math.sqrt(sum(v*v for v in err)/len(err))),limits='Checks file structure, logs and supplied camera projections only. Review rendered pixels, depth, shadows and materials separately.')
def confirm_reviews(manifest,verified,sheets):
 import review
 v0={};full=[]
 for k,name in zip(['render_blender','render_ue'],sheets,strict=True):
  p=Path(name).resolve()
  data=json.loads(p.read_text(encoding='utf-8-sig'))
  v1=review.check(data,p.parent,'ue' if k=='render_ue' else 'final')
  check(v1['passed'],k+' review: '+str(v1['issues']))
  check(data.get('render_sha256')==verified['files'][k]['sha256'],k+' signed review does not reference current file')
  full.append(sha((p.parent/data['views']['whole']).resolve()))
  v0[k]=dict(sheet=p.name,sheet_sha256=sha(p),process=v1)
 check(len(set(full))==2,'Use the corresponding full views in separate review sheets')
 return v0
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('manifest',type=Path);cli.add_argument('--out',type=Path)
 cli.add_argument('--reviews',nargs=2,type=Path,metavar=('BLENDER','UNREAL'))
 a=cli.parse_args();result=verify(a.manifest)
 if a.reviews:result['reviews']=confirm_reviews(a.manifest,result,a.reviews)
 txt=json.dumps(result,indent=2,ensure_ascii=False)
 if a.out:
  with a.out.open('x',encoding='utf8')as f:f.write(txt)
 else:print(txt)
