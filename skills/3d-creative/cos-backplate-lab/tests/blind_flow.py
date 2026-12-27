"""Full release gate regression with tiny deterministic fixtures and an isolated test authority."""
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import patch
import json,sys, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import blind, print_density, review_page as ui, regions
from blind_review import fixture,problem
from trial_support import Trial,issue
from regions import placeholder

def proof(path,w,h,n):
    with path.open('wb')as stream:
        print_density.encoded_png(stream,placeholder(w,h,n))

def exercise(home,t):
    p=fixture(home/'capture')
    base=p.parent
    tiles=base/'tiles'
    tiles.mkdir()
    with patch.object(regions,'Trial',lambda:nullcontext(t)):
        regions.exercise(tiles)
    detail=blind.read(tiles/'check.json')
    detail.pop('html_sha256')
    spec=blind.read(blind.ROOT/'templates/delivery.json')
    spec.update(name='协议样本',edition='QA',shot='临时合成像素',caption='非实际交付',composition='模拟结构',composite='仅限本地测试',limits='无真实场景，专测签名链')
    spec['excluded']={k:'测试夹具' for k in ('clean','psd','exr','stereo','masks','clay','rig','station','structure','revision')}
    q=blind.read(p)
    img=base/q['views']['whole']
    proof(img,199,107,81)
    proof(base/q['views']['before'],199,107,80)
    q['render_sha256']=blind.file_hash(img)
    p.write_bytes(blind.canonical(q))
    (base/'guide.md').write_text('Synthetic protocol test.','utf8')
    proof(base/'tile.png',22,11,81)
    spec['details']=[dict(file='tile.png',name='原像素验证',rect=[11,10,33,21])]
    spec['files'].update(project='tiles/test.blend',guide='guide.md',final=img.name,
        review=p.name,before=q['views']['before'],detail='tiles/check.json',gpu='gpu.json')
    spec['views']['before']='合成检查'
    dev=dict(ok=True,exit=0,slot=0,name='protocol test',backend='CPU',rt=False,
             hardware_rt=False,reason='cpu_trace',label='still-01',size=[199,107],frame=7,sha256=blind.file_hash(img))
    device=dict(schema='cos-cycles-device-1',mode='cpu',action='render',task='still',status='ok',
                selected=dev,attempts=[dict(dev,label='probe-01'),dev],detail_check=detail,fallback=False)
    blind.store(base/'gpu.json',device)
    manifest=base/'审片清单.json'
    blind.store(manifest,spec)
    def run(action):
        return ui.execute(action,manifest,base,base/'proof.html',spec)
    result,_,_=issue(t,p,'frame','final',lambda f:f['rows'][3].update(findings=[problem(level='trace')]))
    assert result['minimum']==9.3
    zoom=run('zoom')[1]
    z=base/zoom['relative']
    data=blind.read(z)
    data.update(reviewer='self',limits='synthetic')
    for row in data['zones']:
        row.update(action='测试跳过自评',final=dict(score=10,note='区域 '+row['id']))
    z.write_bytes(blind.canonical(data))
    code,summary,_,_=run('build')
    assert code and not summary['passed'] and not summary['zoom']['passed']
    issue(t,z,'zoom')
    code,summary,page,report=run('build')
    assert code==0 and summary['passed'],summary['errors']
    assert summary['blind']['final']['verified'] and len(summary['blind'])==3
    assert run('check')[0]==0 and summary['scores']['final']['score']==9.46
    saved=p.read_bytes()
    tamper=blind.read(p)
    tamper['scores']['materials']['rating']=10
    p.write_bytes(blind.canonical(tamper))
    from contextlib import redirect_stdout
    import io
    with redirect_stdout(io.StringIO()):
        code,report2,_,_=run('check')
    assert code!=0 and not report2['passed']
    assert 'final' not in report2['scores']
    p.write_bytes(saved)
    assert run('check')[0]==0
    return page
if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='blind-end-') as root, Trial() as t:
        exercise(Path(root).resolve(),t)
    print('FLOW_OK  locally signed synthetic workflow, old and modified scores rejected')
