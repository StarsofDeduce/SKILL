"""Bind native 16-bit Blender PNG passes in an editable PSD with a composite preview."""
import sys, os, json, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import print_density
import numpy as np, cv2
from psd_tools.psd import PSD
from psd_tools import PSDImage
from psd_tools.psd.header import FileHeader
from psd_tools.psd.image_data import ImageData
from psd_tools.psd.layer_and_mask import MaskData,MaskFlags,LayerAndMaskInformation,LayerInfo,LayerRecord,LayerFlags,LayerRecords,ChannelInfo,ChannelData,ChannelDataList,ChannelImageData,GlobalLayerMaskInfo
from psd_tools.psd.tagged_blocks import TaggedBlocks
from psd_tools.psd.image_resources import ImageResources, ImageResource
from psd_tools.constants import ColorMode, Compression, ChannelID, Tag, Resource
import argparse
if not __debug__:raise RuntimeError("Run without -O so all pixel checks remain active.")
def validate(condition,message):
 if not condition:raise ValueError(message)
ap=argparse.ArgumentParser(description="Make an RGB 16-bit PSD from same-camera RGB and straight RGBA sRGB 16-bit PNGs. Layers ordered bottom to top.")
ap.add_argument('recipe',type=Path)
ap.add_argument('output',type=Path)
ap.add_argument('--icc',type=Path,help="sRGB profile. Defaults to Windows system sRGB.")
a=ap.parse_args()
dest=a.output.resolve()
report=dest.with_suffix('.json')
validate(dest.suffix.lower()=='.psd' and not dest.exists() and not report.exists(),'Choose a new .psd and sidecar name')
d=json.loads(a.recipe.read_text(encoding='utf-8-sig'))
icc=a.icc
if not icc:
 validate(bool(os.environ.get('SystemRoot')), 'Use --icc to select an sRGB profile on this system.')
 icc=Path(os.environ['SystemRoot'])/'System32/spool/drivers/color/sRGB Color Space Profile.icm'
validate(icc.is_file(), 'Specify a valid sRGB ICC profile using --icc')
runs=[];black_masks=set()
for entry in d['layers']:
 n=entry['name']
 validate(isinstance(n,str) and n.strip() and n not in {r[0] for r in runs},'Use distinct layer names')
 visible=entry.get('visible',True)
 validate(type(visible) is bool,'Layer visibility must be true or false')
 black=entry.get('black_mask',False)
 validate(type(black)is bool,'black_mask must be true or false')
 if black:
  validate(len(runs)>0 and entry.get('file'),'A black user mask needs an image above the base')
  black_masks.add(n)
 file=entry.get('file')
 p=(a.recipe.parent/file).resolve() if file else None
 if p:validate(p.is_file() and p.suffix.lower()=='.png',str(p))
 runs.append((n,p,visible))
validate(runs and runs[0][1] and runs[0][2],"A visible RGB background is required")
validate(len(runs)<=8000,'Too many layers for PSD')
reference=d.get('reference_layer')
if reference:validate(any(n==reference and p is not None and not v for n,p,v in runs),'Reference layer should be a hidden full image')
dest.parent.mkdir(exist_ok=True,parents=True)
def array(p):
 a=cv2.imdecode(np.fromfile(p,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
 assert a.dtype==np.uint16 and a.ndim==3 and a.shape[2] in (3,4),(p,a.dtype,a.shape)
 return a
def serialize(a):return a.astype('>u2').tobytes()
h,w,c=array(runs[0][1]).shape
validate(c==3 and max(w,h)<=30000,'Base must be RGB and no dimension can exceed 30000 pixels')
hdr=FileHeader(width=w,height=h,channels=3,depth=16,color_mode=ColorMode.RGB)
blocks=TaggedBlocks()
records=LayerRecords();data=ChannelImageData()
info=LayerAndMaskInformation(layer_info=LayerInfo(),global_layer_mask_info=GlobalLayerMaskInfo(),tagged_blocks=blocks)
resources=ImageResources.new()
resources[Resource.RESOLUTION_INFO]=ImageResource(
 key=Resource.RESOLUTION_INFO,data=print_density.RESOLUTION_INFO)
resources[Resource.ICC_PROFILE]=ImageResource(key=Resource.ICC_PROFILE,data=icc.read_bytes())
recon=np.zeros((h,w,3),dtype='uint16')
result={'width':w,'height':h,'depth':16,'color':'sRGB','layers':[]}
for i,(n,p,vis) in enumerate(runs):
 x=y=0;im=array(p) if p else np.zeros((1,1,4),dtype='uint16')
 if p:
  assert im.shape[:2]==(h,w)
  if im.shape[2]==4:
   mask=im[:,:,3]>0
   assert mask.any()
   cols=np.where(mask.any(0))[0];rows=np.where(mask.any(1))[0]
   x=int(cols[0]);y=int(rows[0])
   im=im[y:rows[-1]+1,x:cols[-1]+1].copy()
   # Transparent samples have no contribution and can be compactly stored.
   im[im[:,:,3]==0,:3]=0
   del mask
 rh,rw=im.shape[:2]
 if n in black_masks:validate(im.shape[2]==3 and (rh,rw)==(h,w),'The optional black mask expects a full-canvas RGB layer')
 if vis and n not in black_masks:
  if im.shape[2]==3:recon[:]=im
  else:
   for j in range(0,rh,256):
    top=im[j:j+256];target=recon[y+j:y+j+top.shape[0],x:x+rw]
    alpha=top[:,:,3:].astype('uint32')
    target[:]=((top[:,:,:3].astype('uint32')*alpha+target.astype('uint32')*(65535-alpha)+32767)//65535).astype('uint16')
 chans=ChannelDataList();chinfo=[]
 for k in [-1,0,1,2]:
  buf=np.full((rh,rw),65535,dtype='uint16') if k==-1 and im.shape[2]==3 else im[:,:,3 if k==-1 else 2-k]
  cd=ChannelData(compression=Compression.ZIP)
  nb=cd.set_data(serialize(buf),rw,rh,16)
  chinfo.append(ChannelInfo(id=ChannelID(k),length=nb+2));chans.append(cd)
 extra=None
 if n in black_masks:
  extra=MaskData(top=0,left=0,bottom=h,right=w,background_color=0,flags=MaskFlags())
  cd=ChannelData(compression=Compression.ZIP)
  nb=cd.set_data(bytes(w*h*2),w,h,16)
  chinfo.append(ChannelInfo(id=ChannelID.USER_LAYER_MASK,length=nb+2));chans.append(cd)
 record=LayerRecord(mask_data=extra,top=y,left=x,bottom=y+rh,right=x+rw,name='Pass %02d'%(i+1),channel_info=chinfo,flags=LayerFlags(visible=vis))
 record.tagged_blocks.set_data(Tag.UNICODE_LAYER_NAME,n)
 record.tagged_blocks.set_data(Tag.LAYER_ID,100+i)
 records.append(record);data.append(chans)
 result['layers'].append(dict(name=n,visible=vis,black_mask=n in black_masks,rect=[x,y,x+rw,y+rh],source=p.name if p else 'empty'))
 print('encoded',n,vis,(x,y,rw,rh),flush=True)
blocks.set_data(Tag.LAYER_16,layer_count=len(records),layer_records=records,channel_image_data=data)
merged=ImageData(compression=Compression.RLE)
merged.set_data([serialize(recon[:,:,i]) for i in (2,1,0)],hdr)
obj=PSD(header=hdr,layer_and_mask_information=info,image_resources=resources,image_data=merged)
estimate=sum(len(cd.data)+4 for row in data for cd in row)+len(merged.data)+len(runs)*4096+len(icc.read_bytes())
validate(estimate<2_000_000_000,'Use a smaller canvas or separate the layers into multiple PSD files')
with print_density.new_output(dest) as pending:
 with pending.open('xb') as fh:obj.write(fh)
print('size',dest.stat().st_size,flush=True)
result['print']=print_density.check(dest)
ps=PSDImage.open(dest)
density=ps.image_resources.get_data(Resource.RESOLUTION_INFO)
validate(density.horizontal==density.vertical==print_density.PPI*65536 and
         density.horizontal_unit==density.vertical_unit==1,'PSD print density did not survive export')
assert ps.size==(w,h) and len(ps)==len(runs) and ps.depth==16
assert ps.image_resources.get_data(Resource.ICC_PROFILE)==icc.read_bytes()
decoded=ps._record.image_data.get_data(ps._record.header)
for k in range(3):assert decoded[k]==serialize(recon[:,:,2-k])
del decoded
for lay,(n,p,vis),entry in zip(ps,runs,result['layers']):
 assert lay.name==n and lay.visible==vis and tuple(lay.bbox)==tuple(entry['rect']),(lay,n)
 x,y,u,v=lay.bbox
 if p:
  aa=array(p)[y:v,x:u]
  if aa.shape[2]==4:aa[aa[:,:,3]==0,:3]=0
 else:aa=np.zeros((1,1,4),dtype='uint16')
 assert lay.has_mask()==(n in black_masks)
 if n in black_masks:
  assert lay.mask is not None and not lay.mask.disabled and tuple(lay.mask.bbox)==(0,0,w,h) and lay.mask.background_color==0
  assert [t.id.value for t in lay._record.channel_info]==[-1,0,1,2,-2]
 for c,cd in zip(lay._record.channel_info,lay._channels):
  k=c.id.value
  if k==-2:
   assert n in black_masks and cd.get_data(w,h,16)==bytes(w*h*2)
   entry['user_mask_verified']='Black user mask, enabled, matches canvas. All 16-bit samples zero.'
   continue
  expected=np.full((v-y,u-x),65535,dtype='uint16') if k==-1 and aa.shape[2]==3 else aa[:,:,3 if k==-1 else 2-k]
  assert cd.get_data(u-x,v-y,16)==serialize(expected),(n,k)
 entry['verified']='All 16-bit channels decoded and equal to source within nonzero alpha.'
print('layer records and channel data verified')
if reference:
 ref=array(next(p for n,p,v in runs if n==reference))
 validate(ref.shape==recon.shape,"Reference must be RGB")
 diff=cv2.absdiff(ref,recon)
 result['difference_from_physical_render_255']={'mean':round(float(np.mean(diff)/257.),3),'p99':round(float(np.quantile(diff,.99)/257.),3)}
with report.open('x',encoding='utf8') as fh:json.dump(result,fh,ensure_ascii=False,indent=2)
print('Verified',dest,report)
