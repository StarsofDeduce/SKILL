"""CPU-only regression checks for render routing. No Blender, UE or driver required."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import gpu_render as gpu
import render_mrq_job as ue
import review_page


def adapter(kind, card, rt=None, slot=0, ok=True, free=0):
    return dict(name=card,id=card+('_OptiX' if kind=='OPTIX' else ''),slot=kind+':'+str(slot),
                backend=kind,rt_hint=rt,driver_ok=ok,free_mib=free)


class Routing(unittest.TestCase):
    def test_cross_platform_policy(self):
        self.assertEqual([d['backend'] for d in gpu.choices([])],['CPU'])
        self.assertEqual(gpu.choices([],mode='rt'),[])
        for name in ('HIP','ONEAPI','METAL'):
            self.assertEqual([(x['backend'],x['rt']) for x in gpu.choices([adapter(name,'a',True)])],
                             [(name,True),(name,False),('CPU',False)])
            self.assertFalse(gpu.choices([adapter(name,'b',False)],'rt'))
            self.assertFalse(gpu.choices([adapter(name,'c',True,ok=False)],'gpu'))
        combo=[adapter('CUDA','a',False),adapter('HIP','other',True),adapter('OPTIX','a',True,free=2048)]
        self.assertEqual(gpu.choices(combo)[0]['backend'],'OPTIX')
        self.assertEqual(gpu.choices(combo,'auto',min_free_mib=4096)[0]['backend'],'CPU')
        self.assertEqual(gpu.choices(combo,'auto',device='hip:0')[0]['name'],'other')
        self.assertEqual(gpu.choices(combo,'auto',device='missing'),[])
        self.assertEqual(gpu.choices(combo,'cpu')[0]['backend'],'CPU')
        self.assertTrue(all(not x['rt'] and x['backend']!='CPU' for x in gpu.choices(combo,'gpu')))
        self.assertEqual(gpu.choices([adapter('OPTIX','x',True),adapter('OPTIX','x',True,1,free=2000)])[0]['slot'],'OPTIX:1')

    def test_runtime_evidence(self):
        selected=dict(adapter('OPTIX','Unit',True),rt=True)
        line='| Path tracing on: Unit (OptiX) [Unit_OptiX]\n | Hardware Ray-Tracing: On\n'
        cpu='| Path tracing on: Other (CPU) [CPU]\n | Hardware Ray-Tracing: Off\n'
        self.assertEqual(gpu.parse_trace(line,selected)[:2],(True,True))
        for log in [cpu,'GPU loaded',line+cpu,line.replace('On','Off'),line.splitlines()[0]]:
            self.assertFalse(gpu.parse_trace(log,selected)[0])
        self.assertFalse(gpu.parse_trace(line+line,selected,3)[0])
        self.assertTrue(gpu.parse_trace(line*3,selected,3)[0])
        self.assertEqual(gpu.classify('CUDA error: Out of memory',72,''),'memory')

    def test_fallback_order(self):
        d=[adapter('OPTIX','one',True),adapter('CUDA','one',False)]
        for reason, expected in [('device',['OPTIX','CUDA']),('memory',['OPTIX','CPU']),
                                 ('invalid_input_or_scene',['OPTIX'])]:
            test=gpu.Run.__new__(gpu.Run)
            test.report={'attempts':[]}
            test.root=Path('example')
            test.args=SimpleNamespace(mode='auto',action='render',task='still',backend=None,device=None,min_free_mib=0)
            test.inventory=lambda:d
            test.save=lambda:None
            happened=[]
            def fake(dev,task,n):
                if task=='probe':
                    return dict(ok=True)
                happened.append(dev['backend'])
                result=dict(dev,ok=len(happened)>1,reason=reason,hardware_rt=False,output='test.png',label=task+'-01')
                test.report['attempts'].append(result)
                return result
            test.shot=fake
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(test.run(),2 if len(expected)==1 else 0)
            self.assertEqual(happened,expected)

    def test_current_engine(self):
        log=('LogRHI: RHI D3D12 with Feature Level SM6 is supported and will be used.\n'
             'LogRHI:   Name: Test adapter\nLogRendererCore: Ray tracing is enabled.\n'
             'LogRendererCore: Ray tracing shaders are enabled.\n')
        active={'r.RayTracing':1,'r.PathTracing':1,'r.SkinCache.CompileShaders':1}
        ready=ue.path_capability(log,active)
        cfg={'render':'Auto','job':'A','deferred_job':'B'}
        jobs={'A':'PathTracer','B':'Deferred'}
        self.assertTrue(ready['ready'])
        self.assertEqual(ue.choose(cfg,jobs,ready),('A','PathTracer'))
        self.assertEqual(ue.choose({'job':'B'},jobs,ready),('B','PathTracer'))
        with self.assertRaises(ValueError):ue.choose({'job':'B'},{'B':'unsupported'},ready)
        for blocked in (ue.path_capability('',active),ue.path_capability(log,{}),
                        ue.path_capability(log,dict(active,**{'r.PathTracing':0})),
                        ue.path_capability(log.replace('SM6','SM5'),active),
                        ue.path_capability(log,dict(active,**{'r.RayTracing.EnableOnDemand':1,'r.RayTracing.Enable':0})),
                        ue.path_capability(log+'LogRendererCore: Ray tracing is disabled.\n',active)):
            self.assertFalse(blocked['ready'])
            self.assertEqual(ue.choose(cfg,jobs,blocked),('B','Deferred'))
            self.assertEqual(ue.choose({'job':'A'},{'A':'PathTracer'},blocked),('A','Deferred'))
            self.assertEqual(ue.choose({'job':'B'},jobs,blocked),('B','Deferred'))
            with self.assertRaises(ValueError):ue.choose(cfg,{'A':'PathTracer'},blocked)
            with self.assertRaises(ValueError):ue.choose(dict(cfg,render='PathTracer'),jobs,blocked)
        self.assertEqual(ue.choose(dict(cfg,render='Deferred',job='B'),jobs,ready),('B','Deferred'))

    def test_ue_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve()
            log=root/'pair.log'
            p=review_page.Page({},root,root/'test.html')
            def check(data,renderer='MoviePipelineDeferredPass_PathTracer'):
                log.write_text('LogPython: PAIR DEVICE '+json.dumps(data)+'\n'
                               'LogPython: PAIR START First PathTracer 640x360\n'
                               'LogPython: PAIR PASS '+renderer+'\n'
                               'LogPython: PAIR QUEUE END True\n',encoding='utf8')
                return p.ue_report({'log_ue':log})
            data=dict(schema='cos-ue-device-1',take='First',selected='PathTracer',requested='Auto',
                      capability=dict(ready=True,adapter='graphics',rhi='D3D12',blocked=[]))
            self.assertEqual(check(data)['mode'],'PathTracer')
            with self.assertRaises(ValueError):check(data,'MoviePipelineDeferredPassBase')
            data['capability']['ready']=False
            with self.assertRaises(ValueError):check(data)
            log.write_text('Legacy source without device log',encoding='utf8')
            self.assertIsNone(p.ue_report({'log_ue':log}))

    def test_bind_report_to_image(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            folder=root/'still-01'
            folder.mkdir()
            target=folder/'frame.png'
            target.write_bytes(b'synthetic test bytes')
            sh=hashlib.sha256(target.read_bytes()).hexdigest()
            d=dict(label='still-01',ok=True,slot='HIP:0',exit=0,backend='HIP',rt=True,hardware_rt=True,name='device',
                   reason='hardware_trace',size=[10,10],sha256=sh)
            report=dict(schema=gpu.SCHEMA,status='ok',mode='auto',fallback=False,action='render',
                        task='still',selected=d,attempts=[dict(d,label='probe-01'),d])
            def check():
                (root/'gpu.json').write_text(json.dumps(report),encoding='utf8')
                p=review_page.Page(dict(files={'final':'still-01/frame.png'}),root,root/'test.html')
                p.size=[10,10]
                p.link(target)
                return p.cycles_report('final')
            self.assertTrue(check()['hw'])
            report['action']='probe'
            with self.assertRaises(ValueError):check()
            report['action']='render'
            report['mode']='gpu'
            with self.assertRaises(ValueError):check()
            report['mode']='auto'
            probe=report['attempts'][0]
            for k,value in [('name','another'),('slot','HIP:1'),('hardware_rt',False),('ok',False)]:
                original=probe[k]
                probe[k]=value
                with self.assertRaises(ValueError):check()
                probe[k]=original
            d['backend']=probe['backend']='CPU'
            with self.assertRaises(ValueError):check()
            d['backend']=probe['backend']='HIP'
            self.assertTrue(check()['hw'])
            target.write_bytes(b'changed')
            with self.assertRaises(ValueError):check()


if __name__=='__main__':
    unittest.main(verbosity=2)
