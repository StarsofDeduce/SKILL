"""Local, isolated synthetic protocol test. No runtime policy or real images are changed."""
from pathlib import Path
from unittest.mock import patch
import copy
import hashlib
import json
import subprocess
import tempfile
import sys
import os
import string
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import blind
import blind_rules as rules

def expect_error(f):
    try:
        f()
    except (ValueError,TypeError,KeyError,RuntimeError,OSError):
        return
    raise AssertionError('invalid review accepted')

class Trial:
    """Test-only signing authority inside a TemporaryDirectory with a disposable key."""
    def __enter__(self):
        self.hold=tempfile.TemporaryDirectory(prefix='blind-test-')
        self.root=Path(self.hold.name).resolve()
        self.exe=blind.host_paths()[1]
        self.key=self.root/'trial'
        if not self.exe.is_file():
            self.hold.cleanup()
            raise RuntimeError('Signed acceptance tests need system OpenSSH 8.2+')
        self.fresh(self.key)
        self.settings=dict(schema='cos-trust-1',builders=['maker-01'],reviewers={'test-eye':self.pub(self.key)},minimum=9)
        self.mock=patch.object(blind,'policy',return_value=(self.settings,self.exe))
        self.mock.start()
        return self
    def fresh(self,key):
        subprocess.run([str(self.exe),'-q','-t','ed25519','-f',str(key),'-C','fixture','-N',''],check=True,timeout=20)
    def pub(self,key):
        return ' '.join(key.with_suffix('.pub').read_text('ascii').split()[:2])
    def __exit__(self,*exc):
        self.mock.stop()
        self.hold.cleanup()
    def sign(self,p,key=None):
        assert p.is_relative_to(self.root)
        subprocess.run([str(self.exe),'-Y','sign','-f',str(key or self.key),
                        '-n',blind.NAMESPACE,str(p)],capture_output=True,check=True,timeout=15)
        return Path(str(p)+'.sig')

def fill(packet):
    # These sentences identify deterministic manufactured test arrays, not a visual assessment.
    form=blind.read(packet/'observations.json')
    manifest=blind.read(packet/'manifest.json')
    form.update(reviewer='test-eye',run='unit-0001',limits='合成像素只验证签名和扣分通路')
    ev=manifest['subjects'][0]['proof'][0]
    for k,p in zip(rules.AXES,['PH01','PH02','PH06'],strict=True):
        form['comparisons'][k]=dict(photo=p,evidence=ev,where='测试左缘',
            observed=k+'模拟对照用于协议测试',difference=k+'不代表真实画面检验结果')
    for i,(r,slot) in enumerate(zip(form['rows'],manifest['subjects'],strict=True)):
        ident=string.ascii_lowercase[i//26]+string.ascii_lowercase[i%26]
        r.update(evidence=slot['proof'][0],where='测试区域'+ident,
                 observations={k:'合成夹具逻辑检查'+ident+k for k in slot['fields']})
    return form

def issue(trial,p,stage,role=None,mutate=None):
    stage_root=Path(tempfile.mkdtemp(dir=trial.root))
    packet=stage_root/'packet'
    blind.export_packet(p,stage,'maker-01',packet,role)
    form=fill(packet)
    if mutate:
        mutate(form)
    observations=stage_root/'draft.json'
    blind.store(observations,form)
    reply=stage_root/'reply.json'
    blind.report_observations(packet,observations,reply)
    signature=trial.sign(reply)
    receipt=blind.apply(p,reply,signature)
    return receipt,packet,form
