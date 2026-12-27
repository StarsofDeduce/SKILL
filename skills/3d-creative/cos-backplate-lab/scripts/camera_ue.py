"""UE5 companion for camera_blender.py. Read a static, horizontal-fit CineCamera in the currently loaded map.
Launch an unattended editor in a fresh process, with the correct map on the command line. Does not load or save maps.
Supply -PairSpec="absolutePath/spec.json" -PairOutput="absolutePath/output.json"
The input requires 'level' (e.g. /Game/Example/LV_Forest), 'camera_label' and 'size' as [W,H].
"""
import unreal as ue,math,re,json
from pathlib import Path
def check(ok,desc):
 if not ok:raise ValueError(desc)
def one(key):
 text=ue.SystemLibrary.get_command_line()
 m=re.search(r'(?:^|\s)-'+key+r'=(?:"([^"]+)"|([^\s"]+))',text,re.I)
 check(m,'Missing -'+key)
 out=Path(m.group(1)or m.group(2))
 check(out.is_absolute()and out.suffix.lower()=='.json','Use absolute JSON file paths')
 return out
def read(spec):
 def p(x,k):return x.get_editor_property(k)
 def vec(v):return list(map(float,v.to_tuple()))
 world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
 level=world.get_path_name().split('.')[0]
 check(level==spec['level'],'Expected '+spec['level']+' actually '+level)
 pool=ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
 cams=[a for a in pool if isinstance(a,ue.CineCameraActor)and a.get_actor_label()==spec['camera_label']]
 check(len(cams)==1,'Need one uniquely labeled level CineCameraActor')
 actor=cams[0]
 lens=actor.get_cine_camera_component()
 fb=p(lens,'filmback')
 w,h=spec['size'];sw,sh=float(p(fb,'sensor_width')),float(p(fb,'sensor_height'))
 fl=float(p(lens,'current_focal_length'))
 check(min(w,h,sw,sh,fl)>0 and abs(sw/sh-w/h)<.0001,'Gate and output aspect ratios differ. Inspect sensor fit, crop and any bars.')
 check('PERSPECTIVE'in str(p(lens,'projection_mode')).upper(),'Use a perspective camera')
 angle=float(p(lens,'current_horizontal_fov'))
 check(abs(math.degrees(2*math.atan(.5*sw/fl))-angle)<.005,'Check anamorphic squeeze or horizontal fit')
 check(abs(float(p(lens,'overscan')))<1e-5,'Overscan changes the frame')
 pos=vec(lens.get_world_location())
 cam=dict(size=[w,h],position_m=[n*.01 for n in pos],forward=vec(lens.get_forward_vector()),right=vec(lens.get_right_vector()),up=vec(lens.get_up_vector()),sensor_mm=sw,focal_mm=fl)
 data=dict(camera=cam,level=level,camera_path=actor.get_path_name(),fov_degrees=angle,aperture=float(p(lens,'current_aperture')),focus_manual_cm=float(p(p(lens,'focus_settings'),'manual_focus_distance')),note='Read the component transform of a static level camera. Check MRQ overscan, lens shift, filmback, aspect constraints, Sequencer overrides, modifiers, lens distortion and image processing independently. Assumes 1 UU = 1 cm.')
 return data
def run():
 cfg=json.loads(one('PairSpec').read_text(encoding='utf-8-sig'))
 val=read(cfg)
 with one('PairOutput').open('x',encoding='utf8')as f:json.dump(val,f,indent=2,ensure_ascii=False)
 ue.log('PAIR CAMERA OK '+val['level']+' '+str(val['camera']['size']))
if __name__=='__main__':run()
