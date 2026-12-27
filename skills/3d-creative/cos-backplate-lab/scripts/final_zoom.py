"""Post-render, full-resolution 4x4 inspection for the offline review page.

The input is the delivered image, never a preview. This module neither admits
a render nor generates any scores. See detail_gate for pre-render evidence.
"""
import hashlib
import print_density
import json
import math
import blind
from pathlib import Path

SCHEMA = 'cos-final-zoom-1'
NAMES = {'final':'成片', 'clean':'净底', 'before':'修订前', 'ue':'UE5'}
GRID = tuple(row + str(i) for row in 'ABCD' for i in range(1,5))

def require(test, why):
    if not test:
        raise ValueError(why)

def rectangles(w, h):
    require(type(w) is int and type(h) is int and min(w,h) >= 4, '画幅至少 4 × 4 像素')
    return [(k, [i*w//4, j*h//4, (i+1)*w//4, (j+1)*h//4])
            for j in range(4) for i in range(4) for k in [GRID[4*j+i]]]

def needed(v):
    return isinstance(v,str) and v.strip().casefold() not in (
        '', '-', '待定', '待填', '待查', '未核', '待复核', '未填', 'none','n/a')

def folder(root, key, create):
    p=root
    for name in ('04_审片', '全图16区', key):
        p=p/name
        require(not p.is_symlink() and not getattr(p,'is_junction',lambda:False)()
                and p.resolve()==p and p.is_relative_to(root), '放大精修目录不能指向其他位置')
        if create:
            p.mkdir(exist_ok=True)
        require(p.is_dir(), '缺放大精修目录，请运行 zoom 或 build')
    return p

def checked_path(home, name):
    p=home/name
    require(p.parent == home and p.resolve()==p and not p.is_symlink()
            and (not p.exists() or p.is_file()),'放大精修路径冲突 '+name)
    return p

def decode(p):
    import cv2
    import numpy as np
    try:
        result=cv2.imdecode(np.fromfile(p,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
    except cv2.error as error:
        raise ValueError('无法解码 '+p.name) from error
    require(result is not None and result.dtype in (np.uint8,np.uint16)
            and (result.ndim==2 or (result.ndim==3 and result.shape[2] in (3,4))),
            '需要可读的 8 或 16 位图像 '+p.name)
    return result

def colour_chunks(path):
    # Retain the original PNG colour interpretation without applying an extra gamma.
    if path.suffix.lower()!='.png':
        return b''
    data=bytearray()
    with path.open('rb')as f:
        require(f.read(8)==b'\x89PNG\r\n\x1a\n','PNG 文件头异常')
        while True:
            raw=f.read(8)
            require(len(raw)==8,'PNG 数据不完整')
            size=int.from_bytes(raw[:4],'big')
            if raw[4:]in (b'IDAT',b'IEND'):
                break
            if raw[4:]in (b'iCCP',b'cICP',b'sRGB',b'gAMA',b'cHRM'):
                require(size<=16*1024*1024,'色彩配置过大，请核实原文件')
                data.extend(raw+f.read(size+4))
            else:
                f.seek(size+4,1)
    return bytes(data)

def exact_image(full, rect, dest, chunks, create):
    import cv2
    import numpy as np
    x,y,r,b=rect
    region=full[y:b,x:r]
    if create and not dest.exists():
        try:
            ok,raw=cv2.imencode('.png',region,[cv2.IMWRITE_PNG_COMPRESSION,3])
        except cv2.error as error:
            raise ValueError('无法写出原寸裁片 '+dest.name) from error
        require(ok and bytes(raw[12:16])==b'IHDR','裁片编码失败')
        with print_density.new_output(dest) as pending:
            with pending.open('xb') as out:
                print_density.encoded_png(out,raw,chunks)
    require(dest.is_file(),'缺原寸裁片 '+dest.name)
    print_density.check(dest)
    back=decode(dest)
    require(back.dtype==region.dtype and np.array_equal(region,back)
            and colour_chunks(dest)==chunks, '裁片像素、位深或色彩信息与来源不符 '+dest.name)

def sources(page):
    spec=page.j
    cfg=spec.get('zoom',{})
    require(isinstance(cfg,dict),'zoom 应为对象')
    imgs={}
    def add(role,raw,rel=None):
        p=page.path(raw,rel)
        if role!='before':
            print_density.check(p)
        meta=page.picture(p.name,p.parent)
        require(meta['bits'] in (8,16),'放大精修需要 8 或 16 位原图')
        if imgs:
            require(meta['size']==imgs['final']['size'],'对照图与主图的像素尺寸必须一致')
        data=page.cache[p]
        require(not any(q['sha256']==data['sha256']for q in imgs.values()),
                '请提供真实的独立图像，不能重复引用 '+p.name)
        imgs[role]=dict(file=p.relative_to(page.root).as_posix(),sha256=data['sha256'],
                        size=meta['size'],bits=meta['bits'])
    add('final',page.key('final'))
    if 'clean' not in spec.get('excluded',{}) and page.key('clean'):
        add('clean',page.key('clean'))
    if spec.get('ue',{}).get('requested') is True and spec['ue'].get('manifest'):
        job=page.path(spec['ue']['manifest'])
        add('ue',page.doc(spec['ue']['manifest'])['render_ue'],job.parent)
    if cfg.get('before'):
        add('before',cfg['before'])
    elif page.key('before'):
        p=page.path(page.key('before'))
        if page.picture(p.name,p.parent)['size']==imgs['final']['size']:
            add('before',page.key('before'))
    return imgs

def preflight(page):
    raw=page.key('detail')
    if not raw:
        return {},None
    base=page.path(raw).parent
    gate=page.doc(raw)
    capture=page.doc('tiles.json',base)
    sheet=page.doc('review.json',base)
    require(gate.get('passed') is True and gate['camera']['size']==page.picture(
            page.key('final'))['size'],'分区证据与交付画幅不一致')
    import detail_gate
    bound=detail_gate.verify(base,archive=True)
    require(bound['passed'] and bound=={k:v for k,v in gate.items() if k!='html_sha256'},
            '出片前的独立盲审缺失或已经失效')
    rows={r['id']:r for r in sheet['zones']}
    out={}
    for item in capture['rows']:
        k=item['id']
        row=rows[k]
        path=page.path(item['file'],base)
        url=page.link(path)
        require(page.cache[path]['sha256']==item['sha256'],'独立实渲已变化 '+k)
        out[k]=dict(url=url,scores=[row[s] for s in ('placement','geometry','surface','wear')],
                    note=row['note'],wear=row['wear_detail'],rect=item['rect'])
    require(set(out)==set(GRID),'实渲区域不齐')
    return out,page.cache[page.path(raw)]['sha256']

def generate(page, create=False):
    """Write only missing derivations. Never overwrite a source or a rating sheet."""
    spec=page.j
    imgs=sources(page)
    size=imgs['final']['size']
    rects=rectangles(*size)
    pre,proof_hash=preflight(page)
    identity=dict(ppi=print_density.PPI,project=spec['name'],edition=spec['edition'],shot=spec['shot'],
                  preflight_sha256=proof_hash,images=imgs)
    encoded=json.dumps(identity,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8')
    token=hashlib.sha256(encoded).hexdigest()[:20]
    base=folder(page.root,token,create)
    files={k:{}for k in GRID}
    for role,shape in imgs.items():
        src=page.path(shape['file'])
        im=decode(src)
        require(list(im.shape[:2])==size[::-1] and im.dtype.itemsize*8==shape['bits'],
                '解码画幅或位深不匹配 '+src.name)
        extra=colour_chunks(src)
        for k,rect in rects:
            out=checked_path(base,k+'_'+NAMES[role]+'.png')
            require(out not in page.block and out!=src,'输出与输入路径冲突')
            exact_image(im,rect,out,extra,create)
            files[k][role]=page.link(out)
        del im
        with src.open('rb')as stream:
            require(hashlib.file_digest(stream,'sha256').hexdigest()==shape['sha256'],
                    '生成裁片时来源图发生了变化，请重试')
    roles=[k for k in imgs if k!='before']
    sheet=checked_path(base,'精修复核.json')
    require(sheet not in page.block,'精修复核路径冲突')
    if create and not sheet.exists():
        blank=dict(schema=SCHEMA,source=identity,minimum=max(9,spec.get('target',9)),reviewer='',limits='',zones=[
            dict(id=k,rect=rect,action='',issues=[],
                 **{role:dict(score=None,note='') for role in roles}) for k,rect in rects])
        with sheet.open('x',encoding='utf-8',newline='\n')as f:
            json.dump(blank,f,ensure_ascii=False,indent=2)
            f.write('\n')
    data=page.doc(sheet.name,base)
    require(data.get('schema')==SCHEMA and data.get('source')==identity,
            '来源已变更，请重新检查本版裁片，保留旧版记录')
    rows=data['zones']
    require(isinstance(rows,list) and len(rows)==16 and
            [(r['id'],r['rect'])for r in rows]==rects,'需要 A1 到 D4 共十六份独立复核，编号和坐标必须与原图相符')
    floor=max(9.0,spec.get('target',9),*(q.get('goal',9.) for q in page.data.get('scores',{}).values()))
    if pre:
        floor=max(floor,page.doc(page.key('detail'))['threshold'])
    require(type(floor) in (int,float) and math.isfinite(floor) and floor<=10,'精修最低分无效')
    receipt=blind.inspect(data,base,'zoom')
    floor=max(floor,receipt.get('threshold',9))
    auth=receipt['passed'] and needed(data.get('reviewer')) and needed(data.get('limits'))
    answer=[]
    for row in rows:
        k=row['id']
        ok=needed(row.get('action')) and row.get('issues')==[]
        require(isinstance(row.get('issues'),list)and all(needed(x)for x in row['issues']),
                '未处理问题应为文本列表 '+k)
        rates={}
        for role in roles:
            grade=row.get(role,{}) if receipt['verified'] else {}
            score=grade.get('score')
            valid=type(score) in (float,int) and math.isfinite(score) and 0<=score<=10
            ok=ok and valid and score>=floor and needed(grade.get('note'))
            rates[role]=dict(score=score if valid else None,note=grade.get('note')or '')
        answer.append(dict(id=k,rect=row['rect'],files=files[k],pre=pre.get(k),results=rates,
                           action=row.get('action')or '',issues=row['issues'],ok=ok))
    for role in roles:
        notes=[q['results'][role]['note'] for q in answer]
        if all(needed(n)for n in notes):
            require(len({s.strip()for s in notes})>1,
                    NAMES[role]+'十六处不能全部用同一句话，需要对应各处细节')
    total=sum(int(q['ok']) for q in answer)
    low={role:min((q['results'][role]['score']for q in answer
                   if q['results'][role]['score']is not None),default=None) for role in roles}
    return dict(version=SCHEMA,rows=answer,size=size,roles={k:NAMES[k]for k in imgs},
                caption=spec.get('zoom',{}).get('caption')or '',threshold=floor,done=total,
                blind=receipt,lowest=low,passed=bool(auth and total==16),reviewer=receipt.get('reviewer',''),
                limits=data.get('limits')or '',sheet=page.link(sheet),
                relative=sheet.relative_to(page.root).as_posix(),files=len(imgs)*16,
                checked_pixels=len(imgs)*size[0]*size[1])

def report(grid):
    if not grid:
        return None
    return {k:grid[k] for k in ('version','relative','files','checked_pixels','lowest','threshold','done','passed','blind')}
