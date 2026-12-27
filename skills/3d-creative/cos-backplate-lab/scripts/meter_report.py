"""Use a measured grey ball and four diffuse chips to compare linear EXR, display and light contrast.
The 'reference' must be an actual photo_rig.py geometry JSON, optionally with full-resolution pixel coordinates from that rig.
Use measurements only on the same calibrated perspective and aspect ratio. No adjustment to images is performed.
"""
import math,json,sys,argparse
from pathlib import Path
import cv2,numpy as np
import OpenEXR as exr
def valid(val,msg):
 if not val:raise ValueError(msg)
def measure(ref,file,display=None,part=None):
 geometry=json.loads(Path(ref).read_text(encoding='utf-8-sig'))
 valid(list(geometry['targets'])==['diffuse'],'Use an isolated grey ball. Capture the mirror separately.')
 valid(len(geometry['patches'])==4,'Expected four reflectances from photo_rig')
 valid(all(not r.get('blocked_by_metal_on_central_sun_ray',False)for r in geometry.get('sun_sample_check',[])),'One or more samples occluded by the second probe')
 x=exr.File(str(file),separate_channels=True)
 valid(len(x.parts)==1 or part,'Select --part for multipart EXR')
 candidates=[p for p in x.parts if p.name()==part]if part else x.parts
 valid(len(candidates)==1,'Ambiguous or unavailable part')
 d=candidates[0]
 header=d.header
 win=header.get('dataWindow');screen=header.get('displayWindow')
 valid(win is not None and screen is not None and np.array_equal(win,screen)and np.all(np.asarray(win[0])==0),'Use uncropped, zero-based EXR')
 def component(k):
  channels=d.channels
  names=[s for s in channels if s==k or (part and s==part+'.'+k)]
  valid(len(names)==1,'Select a unique RGB pass')
  return channels[names[0]].pixels
 colors=[component(c)for c in 'RGB']
 h,w=colors[0].shape
 valid(all(z.shape==(h,w)and np.isfinite(z).all() for z in colors),'Invalid RGB channels')
 scale=w/geometry['width']
 valid(min(h,w)>80 and abs(h-scale*geometry['height'])<.05,'Image aspect ratio differs from probe')
 image=None
 if display is not None:
  image=cv2.imdecode(np.fromfile(display,'u1'),cv2.IMREAD_UNCHANGED)
  valid(image is not None and image.shape[:2]==(h,w)and image.ndim==3 and image.dtype in [np.uint8,np.uint16],'Display must match EXR size and be RGB')
 def patch(xy,radius):
  x,y=[round(q*scale)for q in xy];r=max(2,round(radius*scale))
  valid(x>=r and y>=r and x+r<w and y+r<h,'Probe sample clipped')
  rect=np.s_[y-r:y+r+1,x-r:x+r+1]
  rgb=[float(np.median(c[rect].astype('f')))for c in colors]
  Y=float(np.dot(rgb,[.2126,.7152,.0722]));valid(Y>0 and math.isfinite(Y),'Invalid luminance')
  block=dict(pixel=[x,y],width=r*2+1,rgb=rgb,Y=Y)
  if image is not None:
   block['display_255']=(np.median(image[rect][:,:,:3],axis=(0,1))[::-1]/(257. if image.dtype==np.uint16 else 1.)).round(2).tolist()
  return block
 cards=[]
 for chip in geometry['patches']:
  extent=np.ptp(np.array(chip['corners']),axis=0)
  response=patch(chip['centre'],.225*float(min(extent)))
  cards.append(dict(reflectance=chip['diffuse_linear'],**response))
 taps={k:patch(v,.00155*geometry['width'])for k,v in geometry['targets']['diffuse']['samples'].items()}
 levels=np.array([c['Y']for c in cards])
 material=np.array([c['reflectance']for c in cards])
 valid((np.diff(levels)>0).all()and (np.diff(material)>0).all()and material.min()>0,'Check patch alignment and shadows')
 idx=int(np.argmin(abs(material-.18)))
 norm=(levels/levels[idx])/(material/material[idx])
 delta=lambda a,b:round(math.log2(taps[a]['Y']/taps[b]['Y']),4)
 return dict(source=Path(file).name,part=part,dimensions=[w,h],ref=Path(ref).name,samples=taps,cards=cards,ev_upper_right_vs_left=delta('upper_right','left'),ev_sky_vs_floor=delta('sky','floor'),response_ratio_normalized=norm.round(5).tolist(),max_abs_deviation=round(float(abs(1.-norm).max()),5),note='Assumes a scene-linear Rec.709 RGB signal with known exposure. Compare ratios across versions. Tone curve, retained grade, veil, reflections, local shadow, interreflection or misalignment can affect the ratios. Not an illuminance or camera calibration.')
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__)
 cli.add_argument('reference',type=Path);cli.add_argument('exr',type=Path)
 cli.add_argument('--part');cli.add_argument('--display',type=Path);cli.add_argument('--out',type=Path)
 a=cli.parse_args();r=measure(a.reference,a.exr,a.display,a.part)
 if a.out:
  with a.out.open('x',encoding='utf8')as f:json.dump(r,f,ensure_ascii=False,indent=2)
 print(json.dumps({k:v for k,v in r.items()if k not in ['samples','cards','note']},ensure_ascii=False))
