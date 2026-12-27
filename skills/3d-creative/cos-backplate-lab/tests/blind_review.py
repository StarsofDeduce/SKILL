"""Negative and positive regressions for the independent review boundary, no production trust."""
from pathlib import Path
import copy
import hashlib
import json
import struct
import sys
import tempfile
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import blind
import blind_rules as rules
import review
from regions import placeholder
from trial_support import Trial,expect_error,fill,issue

def fixture(d):
    d.mkdir()
    record=blind.read(blind.ROOT/'templates/review.json')
    record.update(camera_lock='SECRET CAMERA ID', iteration='SECRET VERSION', reviewer='SECRET CREATOR')
    record['gates']=dict.fromkeys(record['gates'],True)
    for i,key in enumerate(review.VIEWS):
        name='SECRET FILE '+key+'.png'
        data=placeholder(18,23,i)
        marker=b'tEXtAuthor\x00SECRET EXIF'
        chunk=struct.pack('>I',len(marker)-4)+marker+struct.pack('>I',zlib.crc32(marker))
        (d/name).write_bytes(data[:33]+chunk+data[33:])
        record['views'][key]=name
    record['render_sha256']=rules.file_hash(d/record['views']['whole'])
    for v in record['scores'].values():
        v.update(rating=10,view='whole',reason='SECRET SELF RATING')
    (d/record['assets_csv']).write_text('id,source,scale,silhouette,construction,surface,age,support,variation,check,proof\n'
        'fixture,SECRET CHAIN,5,s,h,f,g,p,q,pass,SECRET FILE hero.png\n','utf-8')
    witness=d/'SECOND.png'
    witness.write_bytes(placeholder(17,11,78))
    record['witnesses']={'detail':dict(file=witness.name,sha256=rules.file_hash(witness),subjects=['materials'])}
    path=d/'grade.json'
    blind.store(path,record)
    return path

def problem(code='MAT',level='local',loc='右下石板'):
    return dict(rule=code,level=level,where=loc,observation='石板倒影跨过凹槽没有中断',repair='拆开粗糙度和积水遮罩')

def test_rules(packet,form):
    data,photos=blind.review_packet(packet)
    assert len(photos)==28
    assert not any('SECRET' in f.name or b'SECRET' in f.read_bytes() for f in packet.rglob('*') if f.is_file())
    assert not any(w in (packet/'manifest.json').read_text('utf8') for w in ['maker-01','minimum','threshold','final','blender','scores'])
    assert all('rating' not in row and 'score' not in row for row in form['rows'])
    def calculate(x):
        return rules.evaluate(data,x,photos)
    def altered(edit):
        c=copy.deepcopy(form)
        edit(c)
        return c
    for edit in [
       lambda f:f['rows'].pop(),
       lambda f:f['rows'][1].update(id='camera'),
       lambda f:f['rows'][1].update(rating=10),
       lambda f:f['rows'][1].update(observations={}),
       lambda f:f['rows'][1].update(evidence='../other'),
       lambda f:f['rows'][1].update(second=dict(evidence='whole',reason='同一张图片不允许再次作为独立复核')),
       lambda f:f['comparisons']['surface'].update(photo='PH01'),
       lambda f:f['comparisons']['light'].update(photo='PH99'),
       lambda f:f['comparisons']['depth'].update(photo='PH23'),
       lambda f:f['comparisons']['light'].update(difference='待查'),
       lambda f:f['rows'][3].update(findings=[problem('XYZ')]),
       lambda f:f['rows'][3].update(findings=[problem('GEO')]),
       lambda f:f['rows'][3].update(findings=[problem(),problem()]),
       lambda f:f['rows'][3].update(findings=[problem(level='free')]),
       lambda f:f['rows'][0].update(observations={'camera':f['rows'][1]['observations']['composition']}),
       lambda f:f.update(case='stale'),
    ]:expect_error(lambda:calculate(altered(edit)))
    for level,value in [('trace',9.3),('local',8.9),('obvious',8.3),('critical',6.5)]:
        x=altered(lambda f:f['rows'][3].update(findings=[problem(level=level)]))
        result=calculate(x)
        summary=rules.summary(data,x,result,9)
        assert summary['minimum']==value and summary['passed']==(level=='trace')
        if level=='local':
            assert summary['weighted']==9.38 and summary['below']==['materials']
    x=altered(lambda f:f['rows'][3].update(findings=[problem(),problem(level='trace',loc='左侧石板')]))
    assert calculate(x)['rows'][3]['ratings']['materials']==8.7
    x['rows'][3]['second']=dict(evidence='W00001',reason='第二幅为独立的合成校验样本只验证规则是否生效')
    assert calculate(x)['rows'][3]['ratings']['materials']==9.2
    x['rows'][3]['findings']=[problem(loc='左侧砖面区'+chr(65+i)) for i in range(20)]
    assert calculate(x)['rows'][3]['ratings']['materials']==0
    x=altered(lambda f:f['rows'][3].update(unresolved=['边缘像素被遮挡需要新的附图']))
    assert not rules.summary(data,x,calculate(x),9)['passed']
    x=altered(lambda f:f['rows'][3].update(findings=[problem(level='trace')]))
    assert not rules.summary(data,x,calculate(x),9.4)['passed']
    bank=packet/'photo-bench'/'PH01.jpg'
    raw=bank.read_bytes()
    bank.write_bytes(raw+b' ')
    expect_error(lambda:blind.review_packet(packet))
    bank.write_bytes(raw)
    hidden=packet/'whole.png'
    raw=hidden.read_bytes()
    hidden.write_bytes(raw+b' ')
    expect_error(lambda:blind.review_packet(packet))
    hidden.write_bytes(raw)

def test_frame(t):
    draft=t.root/'draft-trust.json'
    generated=blind.policy_template(t.key.with_suffix('.pub'),'maker-01','test-eye',draft,9)
    assert generated['status']=='DRAFT_ONLY' and blind.read(draft)==t.settings
    blind.validate_trust(blind.read(draft))
    expect_error(lambda:blind.validate_trust(dict(t.settings, builders=['test-eye'])))
    expect_error(lambda:blind.validate_trust(dict(t.settings,minimum=8.9)))
    expect_error(lambda:blind.validate_trust(dict(t.settings,reviewers=dict(t.settings['reviewers'],also=t.pub(t.key)))))
    expect_error(lambda:blind.policy_template(t.key,'maker-01','test-eye',draft,9))
    p=fixture(t.root/'frame')
    home=p.parent
    signed,packet,form=issue(t,p,'frame','final')
    assert signed['passed'] and signed['weighted']==9.5
    test_rules(packet,form)
    chunks=t.root/'chunks'
    batch=blind.split(packet,chunks,3)
    assert len(batch['files'])==3
    empty=blind.read(chunks/'lead.json')
    for k,v in form.items():
        if k!='rows':empty[k]=v
    (chunks/'lead.json').write_bytes(rules.canonical(empty))
    for n,name in enumerate(batch['files']):
        doc=blind.read(chunks/name)
        doc['rows']=form['rows'][3*n:3*n+3]
        (chunks/name).write_bytes(rules.canonical(doc))
    joined=t.root/'joined.json'
    blind.combine(packet,chunks,joined)
    assert blind.read(joined)==form
    (chunks/batch['files'][0]).write_bytes((chunks/batch['files'][1]).read_bytes())
    expect_error(lambda:blind.combine(packet,chunks,t.root/'bad.json'))
    entry=blind.read(p)
    assert review.check(entry,home,'final')['passed']
    for alt in ('clean','ue'):
        assert not review.check(entry,home,alt)['passed']
    for edit in [
       lambda x:x['scores']['lighting'].update(rating=10),
       lambda x:x['scores']['lighting'].update(reason='forged'),
       lambda x:x['blind_ticket'].update(builder='test-eye'),
       lambda x:x['blind_ticket'].update(nonce='c'*40),
       lambda x:x.update(reviewer='test-eye-2'),
       lambda x:x['blind_receipt']['answer'].update(reviewer='maker-01'),
       lambda x:x['blind_receipt']['answer']['rows'][3].update(unresolved=['需要检查倒影']),
       lambda x:x['blind_receipt'].update(signature='untrusted'),
       lambda x:x.update(iteration='stale'),
       lambda x:x['gates'].update(physical_pass=False),
       lambda x:x.pop('blind_receipt'),
    ]:
        alt=copy.deepcopy(entry)
        edit(alt)
        assert not review.check(alt,home)['passed']
    for f in [home/entry['assets_csv'],*(home/name for name in entry['views'].values())]:
        old=f.read_bytes()
        f.write_bytes(old+b' ')
        assert not review.check(entry,home)['passed']
        f.write_bytes(old)
    f=fixture(t.root/'reject')
    rejected,_,_=issue(t,f,'frame','clean',lambda x:x['rows'][3].update(findings=[problem()]))
    assert not rejected['passed'] and rejected['weighted']==9.38
    assert not review.check(blind.read(f),f.parent,'clean')['passed']
    g=fixture(t.root/'again')
    unsigned=blind.read(g)
    assert not review.check(unsigned,g.parent)['passed']
    next_packet=t.root/'packet'
    blind.export_packet(g,'frame','maker-01',next_packet,'final')
    prev=g.read_bytes()
    doc=t.root/'doc'
    doc.write_bytes(rules.canonical(form))
    sig=t.sign(doc)
    expect_error(lambda:blind.apply(g,doc,sig))
    counterfeit=t.root/'counterfeit'
    t.fresh(counterfeit)
    fake=t.root/'fake.json'
    fake.write_bytes(rules.canonical(fill(next_packet)))
    invalid=t.sign(fake,counterfeit)
    expect_error(lambda:blind.apply(g,fake,invalid))
    assert g.read_bytes()==prev
    expect_error(lambda:blind.export_packet(g,'frame','test-eye',t.root/'reroll','final'))
    assert not review.check(blind.read(g),g.parent)['passed']
    assert not (t.root/'reroll').exists()
    print('OK  anonymous packet, signed roles, rating tamper, replay, wrong key, altered photos, hard failures')

if __name__=='__main__':
    with Trial() as trial:
        test_frame(trial)
    print('BLIND_OK  no live credential used')
