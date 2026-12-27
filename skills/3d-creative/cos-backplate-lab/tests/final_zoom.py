"""Synthetic pixels for odd sizes, mixed layers, stale data, low scores and missing crops."""
import json, sys, tempfile
from pathlib import Path
import cv2
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import final_zoom as zoom
import print_density
from trial_support import Trial,issue
from review_page import Page, read_json, ROOT

def must(v, message):
    if not v:
        raise AssertionError(message)

def png(path, a):
    ok,b=cv2.imencode('.png',a)
    must(ok,'synthetic fixture')
    if path.name=='before.png':
        b.tofile(path)
    else:
        with path.open('wb') as stream:
            print_density.encoded_png(stream,b)

def write(f,x):
    f.write_text(json.dumps(x,ensure_ascii=False,indent=1),'utf8')

def page():
    p=Page(spec,base,base/'试页.html')
    p.size=[width,height]
    p.data['target']=9.2
    return p

def fail_read(message):
    try:
        zoom.generate(page(),False)
    except (ValueError,KeyError,TypeError,OSError):
        return
    raise AssertionError(message)

with tempfile.TemporaryDirectory() as temp, Trial() as trial:
    base=Path(temp).resolve()/'检查 #01';base.mkdir()
    spec=read_json(ROOT/'templates/delivery.json')
    spec.update(name='小屋',edition='V01',shot='近景',target=9.2)
    width,height=53,29
    metal=np.arange(height*width*3,dtype=np.uint16).reshape(height,width,3)*13
    for role,data in [('final',metal),('clean',np.flipud(metal)),('before',np.fliplr(metal))]:
        name=role+'.png'
        png(base/name,data)
        spec['files'][role]=name
    fail_read('verification must not create a missing grid')
    must(not (base/'04_审片').exists(),'read-only check')
    result=zoom.generate(page(),True)
    must(not result['passed'] and len(result['rows'])==16 and result['files']==48,'false pass')
    f=base/result['relative'];root=f.parent
    x=read_json(f)
    for tile in root.glob('*.png'):
        must(print_density.check(tile)['ppi']==300, 'crop print density')
    coverage=np.zeros((height,width),np.uint8)
    for i,q in enumerate(x['zones']):
        a,b,r,d=q['rect'];coverage[b:d,a:r]+=1
        must(np.array_equal(zoom.decode(root/(q['id']+'_成片.png')),metal[b:d,a:r]),'wrong region')
        q['final'].update(score=9.5,note='合成线复核 '+q['id'])
        q['clean'].update(score=9.4,note='净底复核 '+q['id'])
        q['action']='测试用例 '+str(i)
    must(np.all(coverage==1),'overlap or gap')
    x.update(reviewer='本地合成像素测试',limits='仅测试程序')
    write(f,x);stored=f.read_bytes()
    must(not zoom.generate(page(),False)['passed'],'a self-scored grid cannot pass')
    receipt,_,_=issue(trial,f,'zoom')
    must(receipt['passed'] and receipt['count']==32,'missing signed verdict')
    x=read_json(f)
    stored=f.read_bytes()
    approved=zoom.generate(page(),False)
    must(approved['passed'] and approved['done']==16,'complete fixture')
    must(zoom.generate(page(),True)==approved and stored==f.read_bytes(),'reset old records')
    for low in (9.1999, False, 10.01, '9.9', None):
        x['zones'][8]['clean']['score']=low
        write(f,x);must(not zoom.generate(page())['passed'],'invalid score')
    x['zones'][8]['clean']['score']=9.5
    x['zones'][9]['issues']=['待返回工程修理']
    write(f,x);must(not zoom.generate(page())['passed'],'open issue')
    x['zones'][9]['issues']=[]
    x['zones'][5]['rect'][0]+=1
    write(f,x);fail_read('wrong coordinates')
    f.write_bytes(stored)
    p=root/'C2_净底.png'
    old=p.read_bytes()
    png(p,zoom.decode(p)^1)
    fail_read('mismatched pixels')
    p.write_bytes(old)
    moved=root/'temporary-original.png'
    p.rename(moved);fail_read('missing evidence')
    must(not p.exists(),'read-only check recovered a file')
    moved.rename(p)
    png(base/'final.png',metal^3);fail_read('stale version')
    fresh=zoom.generate(page(),True)
    must(fresh['relative']!=result['relative'] and fresh['done']==0 and stored==f.read_bytes(),'reused or lost decisions')
    spec['files']['clean']=''
    spec['excluded']['clean']='Test one image'
    png(base/'before.png',np.zeros((9,13,3),'uint8'))
    single=zoom.generate(page(),True)
    must(single['files']==16 and list(single['roles'])==['final'],'preview used to replace native pixels')
    spec['zoom']['before']='before.png';fail_read('mismatched prior resolution')
    spec['zoom']['before']='../leak.png';fail_read('file outside project')
    spec['zoom']['before']='';spec['files']['before']=''
    for dims in [(4,4),(11,7),(9,25)]:
        width,height=dims
        image=np.zeros((height,width,4),'uint8')
        image[0,0,:]=[3,100,77,255]
        png(base/'final.png',image)
        t=zoom.generate(page(),True)
        must(t['checked_pixels']==width*height and not t['passed'],'bounds')
    print('OK  signed final and clean, unsigned high results rejected')
    print('OK  native 4x4 crops, odd edges, optional layers, exact pixels, review lock, low score, missing or stale evidence')
