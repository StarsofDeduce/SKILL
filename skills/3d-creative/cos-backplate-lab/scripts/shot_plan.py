"""Offline pinhole planning in pixels and metres. Python 3.10+."""
import json,math,argparse,sys
from pathlib import Path
def cross(a,b):
 x,y,z=a;u,v,w=b
 return (y*w-z*v,z*u-x*w,x*v-y*u)
def vanishing(lines):
 if len(lines)<2:raise ValueError('Provide at least two unbent edges in each direction.')
 a=b=c=d=e=0; normal=[]
 for v0,end in lines:
  u,v,w=cross((*v0,1),(*end,1))
  n=math.hypot(u,v)
  if n<1:raise ValueError('Edge shorter than one pixel')
  u/=n;v/=n;w/=n;normal.append((u,v,w))
  a+=u*u;b+=u*v;c+=v*v;d-=u*w;e-=v*w
 det=a*c-b*b
 if det/(a+c)**2<1e-6:raise ValueError('Nearly parallel image lines. Use a focal bracket or more separated lines.')
 pt=((d*c-b*e)/det,(a*e-b*d)/det)
 rms=math.sqrt(sum((u*pt[0]+v*pt[1]+w)**2 for u,v,w in normal)/len(normal))
 return pt,rms
def plan(s):
 v3,v5=s['resolution'];v4=s.get('sensor_width_mm',36)
 if min(v3,v5,v4)<=0:raise ValueError('Check resolution/sensor.')
 out={'assumptions':'Square pixels, rectilinear perspective, horizontal film fit. All depths on axis. Use the true cropped principal point when known.'}
 cx,cy=s.get('principal_px',[v3/2,v5/2])
 if 'orthogonal_lines' in s:
  (v1,e1),(v2,e2)=map(vanishing,s['orthogonal_lines'])
  f2=-((v1[0]-cx)*(v2[0]-cx)+(v1[1]-cy)*(v2[1]-cy))
  if f2<=0:raise ValueError('No real focal estimate. Check orthogonality, principal point, lens distortion and crop.')
  v6=[v4*math.sqrt(f2)/v3]
  v7=math.degrees(math.atan2(v2[1]-v1[1],v2[0]-v1[0]))
  out.update(vanishing_px=[v1,v2],rms_px=[e1,e2],horizon_angle_in_image_deg=(v7+90)%180-90,horizon_condition='Line is a horizon only for two horizontal world directions. Two lines have no redundancy.')
 else:v6=s.get('focal_mm',[25,35,50])
 out['brackets']=[]
 for mm in v6:
  if mm<=0:raise ValueError('Positive focal length required.')
  fx=v3*mm/v4
  c={'lens_mm':round(mm,4),'fov_x_deg':round(2*math.degrees(math.atan(v3*.5/fx)),3),'focal_px':round(fx,3)}
  if 'framing' in s:
   fr=s['framing'];v0=fr['span_m']/fr['image_fraction_x']
   if fr['span_m']<=0 or not 0<fr['image_fraction_x']<=1:raise ValueError('Invalid span or fractional coverage.')
   c.update(distance_m=round(mm*v0/v4,4),plane_width_m=round(v0,4),plane_height_m=round(v0*v5/v3,4))
  out['brackets'].append(c)
 out['texture_tests']=[]
 for m in s.get('surfaces',[]):
  if min(m['span_px'],m['uv_repeats'])<=0:raise ValueError('Need positive UV span in tiles and pixels.')
  # UV span can be < 1. Use the most magnified zone of each UV island.
  need=math.ceil(m['span_px']/m['uv_repeats']*m.get('oversample',1.25))
  out['texture_tests'].append(dict(id=m['id'],pixels_per_tile=need,try_side=2**math.ceil(math.log2(max(1,need))),available_ratio=round(m['map_side']/need,3) if 'map_side' in m else None))
 return out
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('input',type=Path);ap.add_argument('--out',type=Path)
 a=ap.parse_args()
 result=json.dumps(plan(json.loads(a.input.read_text(encoding='utf-8-sig'))),ensure_ascii=False,indent=2)
 if a.out:
  with a.out.open('x',encoding='utf8') as f:f.write(result+'\n')
 else:print(result)
