"""Verify a Cycles device, capture 16 local regions and require a signed-off review before a final frame.

Python 3.11+, standard library. Runs isolated Blender processes. The GPU inventory
is queried on each host. Never saves user preferences or the source project.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
import struct

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_dual
import detail_gate as gate
import print_density

BACKENDS = ('OPTIX','HIP','ONEAPI','METAL','CUDA')
SCHEMA = 'cos-cycles-device-1'
ALLOWED = {'light':'probe_series.py','ball':'photo_rig.py','coverage':'render_coverage.py'}


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def memory_info():
    # Optional tie breaker only. Never infer RT support from a model name or memory size.
    executable=shutil.which('nvidia-smi')
    if not executable:
        return {}
    try:
        out=subprocess.run([executable,'--query-gpu=pci.bus_id,memory.total,memory.free',
                            '--format=csv,noheader,nounits'],capture_output=True,timeout=5,
                           text=True,encoding='utf-8',errors='replace',check=True)
        result={}
        for line in out.stdout.splitlines():
            bus,total,free=(p.strip() for p in line.split(','))
            key=bus.split('.')[0][-10:].lower()
            if total.isdecimal() and free.isdecimal():
                result[key]={'vram_mib':int(total),'free_mib':int(free)}
        return result
    except (OSError,ValueError,subprocess.SubprocessError):
        return {}


def choices(devices,mode='auto',backend=None,device=None,min_free_mib=0):
    """Rank only detected devices. Hardware switches and plain GPU are separate attempts."""
    cpu=dict(backend='CPU',name='CPU',id='CPU',rt=False,slot='CPU')
    if mode=='cpu':
        return [cpu]
    gpu=[]
    for d in devices:
        b=d['backend']
        if b not in BACKENDS or d.get('driver_ok') is False:
            continue
        if min_free_mib and d.get('free_mib',-1)<min_free_mib:
            continue
        if backend and b!=backend:
            continue
        if device and device.casefold() not in (d['slot'].casefold(),d['name'].casefold()):
            continue
        if mode in ('auto','rt') and b!='CUDA' and d.get('rt_hint') is not False:
            gpu.append(dict(d,rt=True))
        if mode in ('auto','gpu') and b!='OPTIX':
            gpu.append(dict(d,rt=False))
    # One GPU per attempt. Never pool the memory of two adapters.
    gpu.sort(key=lambda d:(not d['rt'],d.get('optimized') is False,
                           -d.get('free_mib',0),-d.get('vram_mib',0),
                           BACKENDS.index(d['backend']),d['slot']))
    if mode=='auto' and not (backend or device):
        gpu.append(cpu)
    return gpu


def parse_trace(log, expected, count=1):
    """Require the path tracer's device report, not an adapter/denoiser initialization line."""
    section=log.split('COS_CYCLES_BEGIN',1)[-1].split('COS_CYCLES_END',1)[0]
    entries=re.split(r'Path tracing on:\s*',section,flags=re.I)[1:]
    if len(entries)<count:
        return False,None,'missing_device_trace'
    states=[]
    for raw in entries:
        description=raw.splitlines()[0].strip()
        if '['+expected['id']+']' not in description:
            return False,None,'unexpected_tracing_device'
        m=re.search(r'Hardware Ray[- ]Tracing:\s*(On|Off)\b',raw,re.I)
        states.append(m.group(1).lower()=='on' if m else None)
    if len(set(states))!=1:
        return False,None,'inconsistent_trace'
    hw=states[0]
    if expected['backend']=='CPU':
        return (False,hw,'unexpected_rt') if hw else (True,False,'cpu_trace')
    if expected['rt'] and hw is not True:
        return False,hw,'rt_not_confirmed'
    if not expected['rt'] and hw is True:
        return False,hw,'rt_not_disabled'
    return True,hw,'hardware_trace' if hw else 'gpu_trace'


def classify(log,code,error):
    detail=log+'\n'+error
    if code=='timeout':
        return 'timeout'
    if re.search(r'out of (?:device |gpu |video |shared )?memory|failed to allocate|memory allocation failed|cuda_error_out_of_memory',detail,re.I):
        return 'memory'
    if re.search(r'(?:driver|optix|kernel|device).{0,80}(?:failed|error|lost|not supported)|'
                 r'hip(?:rt)? error|cuda error|no compatible|could not initialize|unavailable|'
                 r'device not found|OSL requires|Path guiding requires',detail,re.I):
        return 'device'
    if error or code in (2,64,72):
        return 'invalid_input_or_scene'
    return 'worker_exit'


def executable(arg):
    value=arg or os.environ.get('BLENDER_BIN') or 'blender'
    answer=shutil.which(value)
    if not answer:
        path=Path(value).expanduser()
        if path.is_file():
            answer=str(path.resolve())
        elif not arg and not os.environ.get('BLENDER_BIN'):
            if sys.platform=='darwin':
                default=Path('/Applications/Blender.app/Contents/MacOS/Blender')
                if default.is_file():
                    answer=str(default)
            elif os.name=='nt' and os.environ.get('ProgramFiles'):
                base=Path(os.environ['ProgramFiles'])/'Blender Foundation'
                matches=list(base.glob('Blender */blender.exe'))
                if len(matches)==1:
                    answer=str(matches[0])
    if not answer:
        raise ValueError('Set --blender to the Blender executable or set BLENDER_BIN.')
    return str(Path(answer).resolve())


def public(device):
    return {k:v for k,v in device.items() if k in
            ('name','backend','slot','rt','driver_ok','optimized','rt_hint','vram_mib','free_mib')}


class Run:
    def __init__(self,a):
        self.args=a
        self.blender=executable(a.blender)
        self.root=a.folder.expanduser().resolve()
        if self.root.is_relative_to(HERE.parent):
            raise ValueError('Use a new directory outside the skill')
        self.root.mkdir(parents=True,exist_ok=False)
        self.logs=self.root/'diagnostics'
        self.logs.mkdir()
        self.report=dict(schema=SCHEMA,action=a.action,task=a.task,mode=a.mode,os=platform.system(),min_free_mib=a.min_free_mib,
                         devices=[],discovery=[],attempts=[],status='running',selected=None)
        self.env=os.environ.copy()
        if a.cache:
            self.env['COS_BLENDER_CACHE']=str(Path(a.cache).expanduser().resolve())
        for k in ('COS_BLENDER_CACHE','BLENDER_BIN'):
            if k in self.env and not self.env[k]:
                del self.env[k]
        if self.env.get('COS_BLENDER_CACHE'):
            cache=Path(self.env['COS_BLENDER_CACHE']).resolve()
            if cache.is_relative_to(HERE.parent):
                raise ValueError('Put cache outside the skill')
            self.env['COS_BLENDER_CACHE']=str(cache)
            for name,folder in [('TEMP','Temp'),('TMP','Temp'),('TMPDIR','Temp'),('BLENDER_TEMP','Temp'),
                                ('CUDA_CACHE_PATH','CUDA'),('OPTIX_CACHE_PATH','OptiX'),('XDG_CACHE_HOME','XDG')]:
                path=cache/folder
                path.mkdir(parents=True,exist_ok=True)
                self.env[name]=str(path)
        self.env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
        self.save()

    def save(self):
        file=self.root/'gpu.json'
        tmp=file.with_suffix('.json.tmp')
        tmp.write_text(json.dumps(self.report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
        tmp.replace(file)

    def call(self,tag,request,timeout):
        job=self.logs/(tag+'.json')
        job.write_text(json.dumps(request,ensure_ascii=False),encoding='utf8')
        log=job.with_suffix('.log')
        result=job.with_suffix('.result.json')
        cmd=[self.blender,'-b','--factory-startup','--disable-autoexec','-noaudio','--debug-cycles']
        if 'scene' in request:
            cmd.append(request['scene'])
        cmd+=['--python-exit-code','72','-P',str(HERE/'cycles_worker.py'),'--',str(job)]
        start=time.monotonic()
        code=None
        with log.open('xb')as output:
            try:
                proc=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,
                                    timeout=timeout or None,env=self.env,check=False)
                code=proc.returncode
            except subprocess.TimeoutExpired:
                code='timeout'
        text=log.read_text('utf8',errors='replace')
        try:
            item=json.loads(result.read_text('utf8')) if result.is_file() else {}
        except (ValueError,OSError):
            item={}
        if 'blender' in item:
            self.report['blender']=item['blender']
        elapsed=round(time.monotonic()-start,3)
        ok=code==0 and item.get('ok') is True
        info=dict(label=tag,ok=ok,seconds=elapsed,exit=code,log=log.relative_to(self.root).as_posix())
        if not ok:
            info['reason']=classify(text,code,item.get('error',''))
        return item,text,info

    def inventory(self):
        a=self.args
        if a.mode=='cpu':
            return []
        if a.backend:
            types=[a.backend]
        else:
            data,_,event=self.call('types',dict(action='types'),a.probe_timeout)
            self.report['discovery'].append(event)
            types=[v for v in BACKENDS if v in data.get('types',[])] if event['ok'] else []
        items=[]
        sizes=memory_info() if any(x in types for x in ('OPTIX','CUDA')) else {}
        for backend in types:
            data,_,event=self.call('list-'+backend,dict(action='list',backend=backend),a.probe_timeout)
            self.report['discovery'].append(event)
            if not event['ok']:
                continue
            for i,d in enumerate(data['devices']):
                d['slot']=backend+':'+str(i)
                bus=re.search(r'(\w{4}:\w\w:\w\w)(?:_OptiX)?$',d['id'])
                if bus and backend in ('OPTIX','CUDA'):
                    d.update(sizes.get(bus.group(1).lower(),{}))
                items.append(d)
                print('DEVICE',d['slot'],d['name'],'driver_ok',d['driver_ok'],'rt_hint',d['rt_hint'],flush=True)
        self.report['devices']=[public(d)for d in items]
        self.save()
        return items

    def complete_tiles(self,item,log,device,dst):
        raw=gate.load(dst/'capture.json')
        gate.require(len(raw['rows'])==16,'Expected 16 camera regions')
        gate.require(raw['source_sha256']==digest(self.args.scene),'The source file changed')
        for row,code in zip(raw['rows'],gate.GRID):
            start='BORDER '+code+' BEGIN'
            stop='BORDER '+code+' END'
            gate.require(log.count(start)==log.count(stop)==1 and log.index(start)<log.index(stop),'Missing border render log '+code)
            chunk=log.split(start,1)[1].split(stop,1)[0]
            ok,hw,reason=parse_trace(chunk,device)
            gate.require(ok and code==row['id'] and row['sha256'] in log.split(stop,1)[1].splitlines()[0],
                         'Unverified region '+code)
            image = (dst/row['file']).resolve()
            gate.require(image.parent==dst.resolve() and image.name==code+'.png', 'Unexpected region path')
            meta = print_density.check(image)
            gate.require(meta['size']==row['size'], 'Region metadata changed '+code)
            row.update(hardware_rt=hw,trace=reason,print=meta)
        raw.update(name=item['name'],backend=device['backend'],ok=True,status='ok',device_info=public(device),
                   through_glass=False)
        file=dst/'tiles.json'
        gate.write(file,raw)
        return file

    def shot(self,d,action,index):
        tag=action+'-'+str(index).zfill(2)
        dst=self.root/tag
        dst.mkdir()
        request=dict(action=action,folder=str(dst),backend=d['backend'],id=d['id'],rt=d['rt'])
        timeout=self.args.probe_timeout
        if action!='probe':
            timeout=self.args.render_timeout
            a=self.args
            request.update(scene=str(a.scene),frame=a.frame,format=a.format,percent=a.percent,
                           samples=a.samples,args=a.extra)
            if action=='tiles':
                request['padding']=a.padding
            elif action=='still':
                request.update(detail=str(a.detail),receipt=a.receipt)
        item,log,event=self.call(tag,request,timeout)
        event.update(public(d))
        if event['ok']:
            ok,hw,reason=parse_trace(log,d,3 if action=='light' else 1)
            if item['device']!=('CPU' if d['backend']=='CPU' else 'GPU') or item['backend']!=d['backend']:
                ok,reason=False,'unexpected_scene_device'
            event.update(ok=ok,hardware_rt=hw,reason=reason,name=item['name'])
            if ok:
                f=(dst/item['image']).resolve()
                if not f.is_relative_to(dst) or not f.is_file():
                    event.update(ok=False,reason='no_output')
                else:
                    try:
                        if action=='tiles':
                            f=self.complete_tiles(item,log,d,dst)
                            event['size']=gate.load(f)['camera']['size']
                        elif f.suffix=='.png':
                            event['size']=verify_dual.png(f)['size']
                            event['print']=print_density.check(f)
                        elif f.suffix=='.exr':
                            event['size']=verify_dual.read_exr(f)
                        else:
                            manifest=json.loads(f.read_text('utf-8'))
                            if len(manifest['files'])!=3:
                                raise ValueError('Missing light exposure')
                            for row in manifest['files']:
                                img=f.parent/row['file']
                                if not img.resolve().is_relative_to(dst) or digest(img)!=row['sha256']:
                                    raise ValueError('Invalid EXR reference')
                                event['size']=verify_dual.read_exr(img)
                        event.update(output=f.relative_to(self.root).as_posix(),sha256=digest(f),
                                     samples=item['samples'],frame=item['frame'],
                                     engine_before=item['original_engine'],denoiser=item.get('denoiser'))
                    except (OSError,ValueError,KeyError,IndexError,TypeError,RuntimeError,struct.error):
                        event.update(ok=False,reason='invalid_output')
        self.report['attempts'].append(event)
        self.save()
        print(tag,event['name'],d['backend'],event['reason'],flush=True)
        return event

    def run(self):
        a=self.args
        found=self.inventory()
        attempts=choices(found,a.mode,a.backend,a.device,a.min_free_mib)
        if not attempts:
            self.report['status']='no_eligible_device'
            self.save()
            return 2
        exhausted=set()
        for index,d in enumerate(attempts,1):
            card=d['id'].removesuffix('_OptiX')
            if card in exhausted:
                continue
            event=self.shot(d,'probe',index)
            if event['ok'] and a.action=='render':
                event=self.shot(d,a.task,index)
            if event['ok']:
                self.report.update(status='ok',selected=event,
                    fallback=any(not x['ok'] for x in self.report['attempts']) or
                             (d['backend']=='CPU' and a.mode=='auto'))
                if a.action=='render' and a.task=='tiles':
                    directory=(self.root/event['output']).parent
                    review=gate.prepare(directory)
                    gate.write(directory/'review.json',review)
                    checks=gate.verify(directory,a.scene,a.frame)
                    html=gate.page(directory,checks)
                    self.save()
                    print('TILES_OK',len(review['zones']),len(review['items']))
                    print('REVIEW',directory/'review.json')
                    print('DETAIL_PAGE',html)
                    print('DETAIL_PENDING Complete the review before a full render.')
                    return 0
                if a.action=='render' and a.task=='still' and getattr(a,'detail',None):
                    approval=gate.admit(a.detail,a.scene,a.frame)
                    gate.require(approval==a.receipt,'Scene or review changed during the exposure')
                    self.report['detail_check']=approval
                self.save()
                print('CYCLES_OK',event['backend'],event['name'],'Hardware RT:',event['hardware_rt'])
                print('OUTPUT',self.root/event['output'])
                return 0
            if event['reason']=='memory':
                exhausted.add(card)
            if not event['label'].startswith('probe-') and event['reason'] in (
                'invalid_input_or_scene','invalid_output','no_output','timeout'):
                break
        self.report.update(status='failed')
        self.save()
        return 2


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['probe','render'])
    p.add_argument('folder',type=Path,help='New output directory, outside the skill.')
    p.add_argument('--blender',help='Path to Blender (default BLENDER_BIN or PATH).')
    p.add_argument('--mode',choices=['auto','rt','gpu','cpu'],default='auto',
                   help='auto: RT, GPU, CPU. rt: verified RT only. gpu: ordinary GPU. cpu: CPU only.')
    p.add_argument('--backend',type=str.upper,choices=BACKENDS,help='Pin backend, disabling cross-backend fallback.')
    p.add_argument('--device',help='Exact adapter name or slot such as OPTIX:0. Disables CPU fallback.')
    p.add_argument('--min-free-mib',type=int,default=0,
                   help='Optional strict free VRAM floor. A positive value excludes GPUs with unknown free memory.')
    p.add_argument('--scene',type=Path,help='A .blend file for render.')
    p.add_argument('--detail',type=Path,help='Approved review folder for this frame. Without it render collects 16 regions.')
    p.add_argument('--padding',type=int,help='Extra border margin in pixels per side. Local review only.')
    p.add_argument('--task',choices=['still','tiles',*ALLOWED],default='still',
                   help='Pass additional arguments for a bundled task after --. Do not give its output name.')
    p.add_argument('--format',choices=['png','exr','multilayer'],default='png')
    p.add_argument('--frame',type=int)
    p.add_argument('--samples',type=int,help='Tile sample limit or final sample override. Tiles default to the smaller of 160 and the scene limit.')
    p.add_argument('--percent',type=int,help='Still resolution percentage. Default: use project value.')
    p.add_argument('--cache',help='Dedicated Blender cache directory, or set COS_BLENDER_CACHE.')
    p.add_argument('--probe-timeout',type=int,default=180,help='Seconds per Blender inventory or test process.')
    p.add_argument('--render-timeout',type=int,default=0,help='Seconds for a real render. 0 disables this timeout.')
    return p


def main(argv):
    p=parser()
    idx=argv.index('--') if '--' in argv else len(argv)
    a=p.parse_args(argv[:idx])
    a.extra=argv[idx+1:]
    if a.mode=='cpu' and (a.backend or a.device):
        p.error('Do not pin GPU devices in CPU mode')
    if (a.min_free_mib<0 or a.probe_timeout<1 or a.render_timeout<0 or
            a.samples is not None and not 1<=a.samples<=16777216 or
            a.percent is not None and not 1<=a.percent<=100):
        p.error('Invalid timeout, samples or percentage')
    if a.detail and (a.action!='render' or a.task!='still'):
        p.error('--detail is only for a final camera render')
    if a.padding is not None and (a.padding<0 or a.action!='render' or a.detail or a.task not in ('still','tiles')):
        p.error('--padding must be a nonnegative value for a region capture')
    if a.action=='probe':
        if a.scene or a.extra or a.task!='still' or a.samples or a.percent or a.format!='png' or a.frame is not None:
            p.error('probe renders its own calibration scene')
    else:
        if not a.scene or not a.scene.is_file() or a.scene.suffix.lower()!='.blend':
            p.error('render needs --scene with a saved .blend file')
        a.scene=a.scene.resolve()
        if a.task=='still' and not a.detail:
            a.task='tiles'
            print('A full camera render requires --detail. Collecting 16 local regions first.')
        if a.task=='still':
            a.detail=gate.resolve(a.detail)
            a.receipt=gate.admit(a.detail,a.scene,a.frame)
            if a.frame is None:a.frame=a.receipt['camera']['frame']
            print('DETAIL_OK',a.receipt['passed_count'],a.receipt['minimum_passed'])
        if a.task=='tiles' and (a.percent or a.format!='png'):
            p.error('Local regions use native 100% samples and PNG. Use --detail for the final output format.')
        if a.task in ('still','tiles') and a.extra:
            p.error('Extra helper options require --task ball, light or coverage')
        if a.task in ALLOWED and (a.percent or a.samples or a.format!='png' or a.frame is not None):
            p.error('Pass task-specific options after --')
        if any(x.startswith('--backend') or x=='--' for x in a.extra):
            p.error('Pin backend outside the helper arguments')
    runner=Run(a)
    try:
        code=runner.run()
    except (KeyboardInterrupt,Exception):
        runner.report['status']='interrupted'
        runner.save()
        raise
    print('DEVICE_REPORT',runner.root/'gpu.json')
    if code:
        print('No acceptable completed render. Check gpu.json and diagnostics.',file=sys.stderr)
    return code


if __name__=='__main__':
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,AttributeError,IndexError,struct.error) as exc:
        print('CYCLES_ERROR',exc,file=sys.stderr)
        raise SystemExit(1)
