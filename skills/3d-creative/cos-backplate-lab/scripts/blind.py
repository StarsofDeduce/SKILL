"""Anonymous review packets and signed, non-editable grade projections for COS Backplate Lab."""
from pathlib import Path
import argparse
import copy
import csv
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import blind_rules as rules
from blind_rules import canonical, require, read, file_hash, fingerprint, PROTOCOL, GRID, WEIGHTS

ROOT=HERE.parent
FRAME_VIEWS=('whole','hero','ground','background')
FRAME_ROLES=('final','clean','ue')
LEVELS=('detail','frame','zoom')
NAMESPACE='cos-backplate-blind-v1'
PNG=b'\x89PNG\r\n\x1a\n'
EXCEPTIONS=(ValueError,TypeError,KeyError,IndexError,OSError,RuntimeError,AttributeError,
            OverflowError,struct.error,csv.Error,subprocess.SubprocessError,ImportError)

def host_paths():
    """Read the policy from the supervisor's fixed system directory. Never use a project or environment override."""
    if os.name=='nt':
        import ctypes
        buf=ctypes.create_unicode_buffer(32768)
        require(ctypes.windll.shell32.SHGetFolderPathW(None,38,None,0,buf)==0,'无法定位受保护的程序目录')
        policy=Path(buf.value)/'COSBackplateLab'/'reviewers.json'
        require(ctypes.windll.kernel32.GetSystemDirectoryW(buf,len(buf))>0,'无法定位 OpenSSH')
        return policy,Path(buf.value)/'OpenSSH'/'ssh-keygen.exe'
    return Path('/etc').resolve()/'cos-backplate-lab'/'reviewers.json',Path('/usr/bin/ssh-keygen')

def policy():
    p,exe=host_paths()
    require(p.is_file() and not p.is_symlink() and p.resolve()==p,
            '缺少独立签发端公钥配置。见 references/blind-review.md，禁止建模端自行注册审片人')
    require(exe.is_file(),'缺少系统 OpenSSH ssh-keygen')
    if os.name!='nt':
        for f in [p,p.parent]:
            stat=f.stat()
            require(stat.st_uid==0 and not stat.st_mode&0o022,'仅允许管理员维护系统信任表')
    j=read(p)
    validate_trust(j)
    return j,exe

def validate_trust(j):
    rules.exact(j,('schema','builders','reviewers','minimum'),'系统信任表')
    require(j['schema']=='cos-trust-1' and type(j['minimum']) in (int,float)
            and 9<=j['minimum']<=10,'信任表版本或门槛无效')
    require(type(j['builders']) is list and type(j['reviewers']) is dict and
            j['builders'] and j['reviewers'],'信任表没有分离角色')
    aliases=[rules.alias(s) for s in j['builders']+list(j['reviewers'])]
    require(len(set(aliases))==len(aliases),'建模方与审片方不得同名')
    keys=list(j['reviewers'].values())
    require(all(type(k) is str and re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/]{68}',k) for k in keys)
            and len(set(keys))==len(keys),'需要各自独立的 Ed25519 公钥，不加注释')

def policy_template(public_key,builder,reviewer,destination,minimum):
    import base64
    require(public_key.suffix=='.pub' and public_key.is_file() and public_key.stat().st_size<4096,
            '只读取小于 4 KiB 的专用 .pub 公钥')
    fields=public_key.read_text('utf-8-sig').split()
    require(len(fields)>=2 and fields[0]=='ssh-ed25519','仅支持 OpenSSH Ed25519 公钥')
    payload=base64.b64decode(fields[1],validate=True)
    require(len(payload)==51 and payload[:19]==struct.pack('>I',11)+b'ssh-ed25519'+struct.pack('>I',32),
            '无效的公钥格式')
    obj=dict(schema='cos-trust-1',builders=[builder],reviewers={reviewer:' '.join(fields[:2])},minimum=minimum)
    validate_trust(obj)
    require(destination.resolve()!=host_paths()[0] and not destination.resolve().is_relative_to(ROOT),
            '仅生成待核对草案。请让管理员独立部署信任表')
    store(destination,obj)
    return dict(status='DRAFT_ONLY',fingerprint='SHA256:'+base64.b64encode(hashlib.sha256(payload).digest()).decode().rstrip('='))

def authenticate(ticket,answer,sig):
    settings,exe=policy()
    reviewer=rules.alias(answer['reviewer'])
    require(ticket['builder'] in settings['builders'] and reviewer in settings['reviewers']
            and reviewer!=ticket['builder'],'制作方或签发人未经登记，或发生自审')
    require(isinstance(sig,str) and sig.startswith('-----BEGIN SSH SIGNATURE-----') and len(sig)<4096,
            '缺少外部签发的 SSHSIG 签名')
    with tempfile.TemporaryDirectory(prefix='cos-verify-') as temp:
        trust=Path(temp)/'trust'
        proof=Path(temp)/'sig'
        trust.write_text(reviewer+' '+settings['reviewers'][reviewer]+'\n','ascii',newline='\n')
        proof.write_text(sig,'ascii',newline='\n')
        proc=subprocess.run([str(exe),'-Y','verify','-f',str(trust),'-I',reviewer,
                             '-n',NAMESPACE,'-s',str(proof)],input=canonical(answer),capture_output=True,
                            timeout=20,check=False)
        require(proc.returncode==0,'签名无效，拒绝改分、冒名或未登记的审片人')
    return settings['minimum']

def store(p,data):
    with p.open('xb') as f:
        f.write(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False).encode('utf8')+b'\n')

def replace(p,value,old):
    require(not p.is_symlink() and p.resolve()==p and p.is_file() and p.read_bytes()==old,'原表已变化或为链接')
    tmp=p.with_name('.'+p.name+'.'+secrets.token_hex(8)+'.new')
    store(tmp,value)
    require(p.read_bytes()==old,'评分表已被另一个进程修改，请重新核对')
    tmp.replace(p)

def neutral_png(data):
    # Preserve encoded 8/16-bit pixels, palette and color transfer. Remove all text, EXIF, custom chunks.
    require(data.startswith(PNG),'盲审图证必须为实拍 PNG。JPEG 辅图请另存为 PNG')
    stream=io.BytesIO(data[8:])
    out=io.BytesIO()
    out.write(PNG)
    seen=[]
    while True:
        head=stream.read(8)
        require(len(head)==8,'PNG 截断')
        n,k=struct.unpack('>I4s',head)
        require(n<=len(data) and n<=512*1024**2,'PNG 数据块异常')
        body=stream.read(n)
        crc=stream.read(4)
        require(len(body)==n and len(crc)==4 and zlib.crc32(body,zlib.crc32(k))==int.from_bytes(crc,'big'),
                '无效 PNG 数据')
        require(k not in (b'acTL',b'fcTL',b'fdAT'),'不接受动态图片')
        if k in (b'IHDR',b'PLTE',b'IDAT',b'IEND',b'tRNS',b'sRGB',b'gAMA',b'cHRM'):
            out.write(head)
            out.write(body)
            out.write(crc)
        seen.append(k)
        if k==b'IEND':
            break
    require(seen[0]==b'IHDR' and seen.count(b'IHDR')==1 and b'IDAT' in seen and not stream.read(1),
            'PNG 结构异常')
    return out.getvalue()

def under(folder,rel):
    require(isinstance(rel,str) and rel.strip() and not Path(rel).is_absolute() and
            ':' not in rel and '\\' not in rel,'图证须为规范相对路径')
    path=(folder/rel).resolve()
    require(path.is_relative_to(folder) and path.is_file(),'图证缺失或位于外部')
    return path

def frame_file(base,rel,home):
    require(isinstance(rel,str) and rel.strip() and not Path(rel).is_absolute() and ':' not in rel,'请使用项目内相对路径')
    f=(base/rel).resolve()
    require(f.is_relative_to(home) and f.is_file(),'引用超出此次交付目录，或缺图')
    return f

def base_data(sheet,stage):
    data=copy.deepcopy(sheet)
    for k in ('blind_ticket','blind_receipt','reviewer'):
        data.pop(k,None)
    if stage=='detail':
        for section in ('zones','items','parts'):
            for r in data.get(section,[]):
                for field in (*rules.LOCAL,'note'):
                    r.pop(field,None)
    elif stage=='frame':
        data.pop('scores',None)
    elif stage=='zoom':
        for r in data['zones']:
            for key in FRAME_ROLES:
                r.pop(key,None)
    return data

def zoom_home(base):
    require(base.parent.name=='全图16区' and base.parent.parent.name=='04_审片','请使用 zoom 产生的原始目录')
    return base.parents[2]

def setup_ticket(sheet_path,stage,role,builder,home=None):
    base=sheet_path.parent
    if stage=='frame':
        require(role in FRAME_ROLES,'全图需指明 final、clean 或 ue')
        home=home.resolve() if home else base
        require(home.is_dir() and base.is_relative_to(home) and home.parent!=home and home!=Path.home(),
                '请选择交付目录')
        up=len(base.relative_to(home).parts)
        require(up<=8,'评分表请放在项目目录内')
    else:
        require(role is None and not home,'只有 frame 使用 --role、--root')
        up=0
    return dict(stage=stage,role=role,builder=rules.alias(builder),nonce=secrets.token_hex(20),up=up)

def manifest(sheet,base,ticket,output=None):
    """One deterministic projection is shared by packaging, import and every gate."""
    rules.exact(ticket,('stage','role','builder','nonce','up'),'盲审票据')
    stage=ticket['stage']
    require(stage in LEVELS and re.fullmatch('[0-9a-f]{40}',ticket['nonce']),'无效盲审票据')
    rules.alias(ticket['builder'])
    require(type(ticket['up']) is int and 0<=ticket['up']<=8 and
            (ticket['role'] in FRAME_ROLES if stage=='frame' else ticket['role'] is None and ticket['up']==0),
            '送审角色或目录无效')
    require(stage!='frame' or all(sheet.get('gates',{}).get(g) is True for g in
        ('brief_matched','no_people','all_assets_reviewed','physical_pass','repeatable','native_crop_reviewed','clean_plate','rights_checked')),
        '全图送审前必须完成八项硬性核对')
    frozen=base_data(sheet,stage)
    images,subjects,source_hashes,order={},{},{},[]
    # Bind private role, builder, version and all non-rating metadata without exporting them.
    def put(code,path):
        require(path.suffix.lower()=='.png' and code not in images,'盲审输入请用 PNG，不能重复编号')
        raw=path.read_bytes()
        source_hashes[code]=hashlib.sha256(raw).hexdigest()
        pix=neutral_png(raw)
        images[code]=dict(sha256=hashlib.sha256(pix).hexdigest(),
                          size=list(struct.unpack('>II',pix[16:24])))
        if output is not None:
            with (output/(code+'.png')).open('xb') as f:
                f.write(pix)
    def add(code,keys,proof,cross,locator=None):
        require(code not in subjects and proof and all(p in images for p in proof+cross),
                '缺少关联的匿名 PNG 辅图，不能猜测不可见细节 · '+code)
        entry=dict(id=code,fields=list(keys),proof=proof,cross=cross)
        if locator is not None:
            require(isinstance(locator,list) and len(locator)==4 and all(type(v) is int for v in locator),
                    '像素框无效')
            entry['rect']=locator
        subjects[code]=entry
    # Optional, separately captured corroborating views. Never promote a source and its own crop.
    extra=sheet.get('witnesses',{})
    require(type(extra) is dict and len(extra)<=10000,'附加视图索引格式有误')
    witnesses={}
    for i,(key,entry) in enumerate(sorted(extra.items())):
        rules.exact(entry,('file','sha256','subjects'),'独立旁证')
        require(isinstance(entry['subjects'],list) and entry['subjects'],'旁证须对应具体检查对象')
        path=under(base,entry['file'])
        require(file_hash(path)==entry['sha256'],'附加证据已经改变')
        code=f'W{i+1:05}'
        put(code,path)
        for subject in entry['subjects']:
            witnesses.setdefault(subject,[]).append(code)
    if stage=='detail':
        import detail_gate as gate
        run,inventory=gate.read_capture(base)
        require(sheet.get('schema')==gate.SCHEMA and sheet['capture_sha256']==file_hash(base/'tiles.json')
                and sheet['inventory_sha256']==file_hash(base/'subjects.json'),'局部曝光或物件清单已改变')
        require(sheet.get('parts_reviewed') is True and sheet.get('inventory_note','').strip() and sheet.get('limits','').strip(),
                '先记录覆盖、限制和合并部件')
        for tile in run['rows']:
            put(tile['id'],under(base,tile['file']))
        proof={}
        for i,(key,meta) in enumerate(sorted(sheet.get('proof',{}).items())):
            path=under(base,meta['file'])
            require(file_hash(path)==meta['sha256'],'附检证据已改变')
            if path.suffix.lower()=='.png':
                proof[key]=f'S{i+1:05}'
                put(proof[key],path)
        expected={o['id']:o for o in inventory['objects']}
        parts=gate.merged_items(sheet,expected)
        require([x['id'] for x in sheet['zones']]==list(GRID) and len(parts)==len(expected)
                and {x['id'] for x in parts}==set(expected),'分区或物件覆盖不全')
        for row,tile in zip(sheet['zones'],run['rows'],strict=True):
            key=row['id']
            extra=[proof[k] for k in row.get('proof',[]) if k in proof]
            add(key,rules.LOCAL,[key],extra+witnesses.get(key,[]),tile['rect'])
            order.append(('zones',key))
        for i,row in enumerate(parts):
            obj=expected[row['id']]
            zs=row['zones']
            require(set(obj.get('zones') or ())<=set(zs)<=set(GRID) and set(row['proof'])<=set(sheet['proof']),
                    '物件关联的区域或附检编号无效')
            require(row.get('inspection') in ('camera','both','supplement'),'物件缺少附检方式')
            extras=[proof[k] for k in row['proof'] if k in proof]
            need_extra=obj.get('extra_required') or not obj.get('zones') or row['inspection']!='camera'
            code=f'O{i+1:06}'
            add(code,rules.LOCAL,extras if need_extra else zs,extras+witnesses.get(code,[]),obj.get('rect'))
            order.append(('items',row['id']))
        floor=sheet['minimum']
    elif stage=='frame':
        root=base if not ticket['up'] else base.parents[ticket['up']-1]
        require(root.parent!=root and root!=Path.home(),'请选择项目目录')
        def ref(rel):
            return frame_file(base,rel,root)
        for key in FRAME_VIEWS:
            put(key,ref(sheet['views'][key]))
        require(sheet['render_sha256']==source_hashes['whole'],'最终画面指纹不符')
        require(len({images[k]['sha256']for k in FRAME_VIEWS})==4,'全图送审需四张不同的实际图证')
        for key in ('before','after'):
            source_hashes[key]=file_hash(ref(sheet['views'][key]))
        ledger=ref(sheet['assets_csv'])
        source_hashes['ledger']=file_hash(ledger)
        with ledger.open(encoding='utf-8-sig',newline='') as f:
            proofs={row['proof'] for row in csv.DictReader(f)}
        source_hashes['asset_proofs']=fingerprint([(x,file_hash(ref(x))) for x in sorted(proofs)])
        for axis in WEIGHTS:
            add(axis,[axis],list(FRAME_VIEWS),witnesses.get(axis,[]))
            order.append(('scores',axis))
        floor=max(9,sheet.get('context',{}).get('user_floor',9))
    else:
        import final_zoom
        require(sheet['schema']==final_zoom.SCHEMA and [z['id'] for z in sheet['zones']]==list(GRID),
                '请先生成原像素十六区')
        root=zoom_home(base)
        layers=sheet['source']['images']
        roles=[v for v in FRAME_ROLES if v in layers]
        require('final' in roles,'缺少主图')
        roles.sort(key=lambda k:fingerprint([ticket['nonce'],k]))
        for idx,role in enumerate(roles):
            group='V'+str(idx+1)
            put(group,under(root,layers[role]['file']))
            require(source_hashes[group]==layers[role]['sha256'],'成片已改变')
            for z in sheet['zones']:
                key=z['id']
                code=group+'-'+key
                put(code,under(base,key+'_'+final_zoom.NAMES[role]+'.png'))
                add(code,['quality'],[code],witnesses.get(role+'-'+key,[]),z['rect'])
                order.append((role,key))
        floor=sheet.get('minimum',9)
    allowed=set(subjects) if stage!='zoom' else {r+'-'+k for r,k in order}
    require(set(witnesses)<=allowed,'旁证关联未知条目')
    primary={v['sha256'] for k,v in images.items() if not k.startswith('W')}
    require(all(v['sha256'] not in primary for k,v in images.items() if k.startswith('W')),
            '不能把原图或已有裁片当作新增机位')
    if sheet.get('target_image'):
        put('target',under(base,sheet['target_image']))
    require(type(floor) in (float,int) and 9<=floor<=10,'验收门槛无效')
    bind=fingerprint([ticket,frozen,source_hashes])
    packet=dict(schema=PROTOCOL,stage=stage,binding=bind,rules=fingerprint(rules.rulebook()),
                images=images,subjects=list(subjects.values()))
    return packet,order,floor

def project(sheet,ticket,answer,packet,order,result):
    out=base_data(sheet,ticket['stage'])
    out['blind_ticket']=ticket
    out['reviewer']=answer['reviewer']
    stage=ticket['stage']
    if stage=='detail':
        local={r['id']:r for r in out['items']+out['parts']}
        zones={r['id']:r for r in out['zones']}
    elif stage=='frame':
        out['scores']={}
    else:
        zones={r['id']:r for r in out['zones']}
    for (section,key),row in zip(order,result['rows'],strict=True):
        note=' · '.join([row['where'],*row['observations'].values()])
        if stage=='detail':
            target=(zones if section=='zones' else local)[key]
            target.update(**row['ratings'],note=note)
        elif stage=='frame':
            out['scores'][key]=dict(rating=row['ratings'][key],view=row['evidence'],reason=note)
        else:
            zones[key][section]=dict(score=row['ratings']['quality'],note=note)
    return out

def verified(sheet,base,stage,role=None):
    require('blind_receipt' in sheet and 'blind_ticket' in sheet,'等待独立 Agent 签名回件，手填分数无效')
    ticket=sheet['blind_ticket']
    require(ticket['stage']==stage and (role is None or ticket['role']==role),'盲审阶段或版本角色不匹配')
    receipt=sheet['blind_receipt']
    rules.exact(receipt,('answer','signature'),'签发记录')
    answer=receipt['answer']
    threshold=authenticate(ticket,answer,receipt['signature'])
    packet,order,floor=manifest(sheet,Path(base).resolve(),ticket)
    result=rules.evaluate(packet,answer,rules.catalog())
    expected=project(sheet,ticket,answer,packet,order,result)
    expected['blind_receipt']=receipt
    require(canonical(expected)==canonical(sheet),'与签名判读不符。禁止手填分数、替换观察或代签')
    return rules.summary(packet,answer,result,max(floor,threshold))

def inspect(sheet,base,stage,role=None):
    try:
        value=verified(sheet,base,stage,role)
        return dict(value,verified=True,reason='' if value['passed'] else '独立盲审有低分或待修项')
    except EXCEPTIONS as exc:
        return dict(verified=False,passed=False,reason='盲审未核实 · '+str(exc)[:360])

def review_packet(folder):
    folder=folder.resolve()
    data=read(folder/'manifest.json')
    require(data['schema']==PROTOCOL and data['rules']==fingerprint(rules.rulebook())
            and canonical(read(folder/'rubric.json'))==canonical(rules.judge_guide()),'盲审协议或评分标准不符')
    for code,meta in data['images'].items():
        require(re.fullmatch(r'[a-zA-Z0-9-]{1,16}',code),'非法图证编号')
        path=under(folder,code+'.png')
        require(file_hash(path)==meta['sha256'],'匿名图证已改变 '+code)
        raw=path.read_bytes()
        require(neutral_png(raw)==raw and list(struct.unpack('>II',raw[16:24]))==meta['size'],'图证包含额外信息 '+code)
    photos=rules.catalog(folder/'photo-bench')
    return data,photos

def export_packet(path,stage,builder,out,role=None,home=None):
    require(path.resolve()==path and path.is_file() and not path.is_relative_to(ROOT),'请选用项目评分表')
    old=path.read_bytes()
    sheet=read(path)
    require('blind_receipt' not in sheet,'已签发的版本请保留。修改画面后新建版本送审')
    require(not os.path.lexists(out) and not out.resolve().is_relative_to(ROOT),'使用技能外的全新盲审目录')
    t=setup_ticket(path,stage,role,builder,home)
    if 'blind_ticket' in sheet:
        saved=sheet['blind_ticket']
        require(dict(t,nonce=saved['nonce'])==saved,'已有任务的制作代号、分工和项目边界不可更改')
        t=saved
    rules.catalog()
    out.mkdir(parents=True)
    data,order,floor=manifest(sheet,path.parent,t,out)
    store(out/'manifest.json',data)
    store(out/'rubric.json',rules.judge_guide())
    store(out/'observations.json',rules.empty_answer(data))
    (out/'photo-bench').mkdir()
    for f in ['index.json',*(r['file'] for r in rules.catalog().values())]:
        shutil.copyfile(rules.BANK/f,out/'photo-bench'/f)
    shutil.copyfile(ROOT/'references'/'reviewer-brief.md',out/'START.md')
    # Store only a private local ticket. No assignment, previous score or target is sent.
    sheet['blind_ticket']=t
    replace(path,sheet,old)
    return dict(status='BLIND_EXPORTED',case=fingerprint(data),stage=stage,subjects=len(order),
                photos=28,images=len(data['images']))

def split(packet,out,size):
    data,_=review_packet(packet)
    require(1<=size<=250 and not os.path.lexists(out) and not out.resolve().is_relative_to(ROOT),'分批大小为 1 至 250，输出须为新目录')
    out.mkdir(parents=True)
    form=rules.empty_answer(data)
    index=[]
    for n,start in enumerate(range(0,len(form['rows']),size)):
        name=f'batch-{n+1:05}.json'
        part=dict(case=form['case'],rows=form['rows'][start:start+size])
        store(out/name,part)
        index.append(name)
    form['rows']=[]
    store(out/'lead.json',form)
    return dict(status='BLIND_BATCHES',case=form['case'],files=index)

def combine(packet,folder,dest):
    data,photos=review_packet(packet)
    answer=read(under(folder.resolve(),'lead.json'))
    require(answer['rows']==[],'主审表内不得放物件行')
    batches=sorted(folder.glob('batch-*.json'))
    require(batches,'没有发现分批回件')
    for part in batches:
        s=read(under(folder.resolve(),part.name))
        rules.exact(s,('case','rows'),'分批回件')
        require(s['case']==answer['case'] and type(s['rows']) is list and s['rows'],'批次不存在或不匹配')
        answer['rows'].extend(s['rows'])
    rules.evaluate(data,answer,photos)
    store(dest,answer)
    return dict(status='BLIND_MERGED_UNSIGNED',subjects=len(answer['rows']))

def report_observations(packet,observations,dest):
    data,photos=review_packet(packet)
    answer=read(observations)
    result=rules.evaluate(data,answer,photos)
    require(not os.path.lexists(dest),'保留已有回件')
    with dest.open('xb') as f:
        f.write(canonical(answer))
    # Never return a passing status without a separate trusted signature.
    return dict(status='UNSIGNED',case=answer['case'],subjects=len(result['rows']),
                findings=result['deductions'],issues=result['errors'])

def apply(path,reply,signature):
    require(path.resolve()==path and path.is_file() and not path.is_relative_to(ROOT),'请选择工程内的普通评分表')
    old=path.read_bytes()
    sheet=read(path)
    require('blind_receipt' not in sheet,'签发记录不可覆写，请保留旧版并对修订版送审')
    ticket=sheet['blind_ticket']
    answer=read(reply)
    require(reply.read_bytes()==canonical(answer),'需使用 submit 生成的原始回件')
    sig=signature.read_text('ascii')
    threshold=authenticate(ticket,answer,sig)
    packet,order,floor=manifest(sheet,path.parent,ticket)
    result=rules.evaluate(packet,answer,rules.catalog())
    projected=project(sheet,ticket,answer,packet,order,result)
    projected['blind_receipt']=dict(answer=answer,signature=sig)
    summary=verified(projected,path.parent,ticket['stage'])
    require(max(floor,threshold)==summary['threshold'],'签发期间门槛变化')
    # A valid rejection is recorded too. A failed signature leaves the local file untouched.
    replace(path,projected,old)
    return dict(summary,status='BLIND_RECORDED' if summary['passed'] else 'REWORK')

def photos_for_page(summary):
    if not summary or not summary.get('verified'):
        return summary
    import base64
    photos=rules.catalog()
    out=copy.deepcopy(summary)
    for item in out['comparisons'].values():
        photo=photos[item['photo']]
        data=(rules.BANK/photo['file']).read_bytes()
        item.update(title=photo['title'],source=photo['source'],cue=photo['observe'],
                    photo_data='data:image/jpeg;base64,'+base64.b64encode(data).decode('ascii'))
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor',help='Verify the independent trust configuration')
    bank=sub.add_parser('bank',help='List real photographic references')
    bank.add_argument('tag',nargs='?',default='')
    p=sub.add_parser('policy-template',help='Make an unsigned trust draft from an independent PUBLIC key')
    p.add_argument('--builder',required=True)
    p.add_argument('--reviewer',required=True)
    p.add_argument('--public-key',type=Path,required=True)
    p.add_argument('--minimum',type=float,default=9)
    p.add_argument('--out',type=Path,required=True)
    p=sub.add_parser('pack',help='Generate a fresh anonymous packet')
    p.add_argument('stage',choices=LEVELS)
    p.add_argument('sheet',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--builder',required=True)
    p.add_argument('--role',choices=FRAME_ROLES)
    p.add_argument('--root',type=Path)
    p=sub.add_parser('split',help='Chunk one large assignment for independent review')
    p.add_argument('packet',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--size',type=int,default=48)
    p=sub.add_parser('merge',help='Validate a complete, ordered batch set before signing')
    p.add_argument('packet',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    for name in ('submit','apply','inspect'):
        p=sub.add_parser(name)
        if name=='submit':
            p.add_argument('packet',type=Path)
            p.add_argument('observations',type=Path)
            p.add_argument('out',type=Path)
        else:
            p.add_argument('sheet',type=Path)
            if name=='apply':
                p.add_argument('reply',type=Path)
                p.add_argument('signature',type=Path)
    a=parser.parse_args()
    if a.command=='doctor':
        rules.catalog()
        print('PHOTO_BANK_OK 28')
        print('TRUST_FILE',host_paths()[0])
        st,exe=policy()
        print('PUBLIC_TRUST_OK',len(st['reviewers']), 'PHOTO_BANK_OK',28)
        return 0
    if a.command=='bank':
        photos=rules.catalog()
        rows=[v for v in photos.values() if a.tag.casefold() in
              ' '.join([v['title'],*v['tags'],*v['axes'],v['observe']]).casefold()]
        for v in rows:
            print(v['id'],v['title'],'/'.join(v['axes']),v['observe'])
        return 0 if rows else 2
    if hasattr(a,'sheet'):
        require(not a.sheet.is_symlink(),'评分文件不能是链接')
    if a.command=='policy-template':
        result=policy_template(a.public_key,a.builder,a.reviewer,a.out,a.minimum)
    elif a.command=='pack':
        result=export_packet(a.sheet.resolve(),a.stage,a.builder,a.out,a.role,a.root)
    elif a.command=='split':
        result=split(a.packet,a.out,a.size)
    elif a.command=='merge':
        result=combine(a.packet,a.folder,a.out)
    elif a.command=='submit':
        result=report_observations(a.packet,a.observations,a.out)
    elif a.command=='apply':
        result=apply(a.sheet.resolve(),a.reply,a.signature)
    else:
        entry=read(a.sheet)
        result=inspect(entry,a.sheet.resolve().parent,entry.get('blind_ticket',{}).get('stage','frame'))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 2 if result.get('passed') is False else 0

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except EXCEPTIONS as exc:
        print('BLIND_PENDING',str(exc),file=sys.stderr)
        raise SystemExit(2)
