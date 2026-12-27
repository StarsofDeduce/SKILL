"""Build and verify one offline contact sheet for an actual scene delivery.
Run this script with Python 3.11+. Never alter source images or scene files.
"""
import argparse
import csv
import hashlib
import html
import json
import math
import os
from pathlib import Path, PureWindowsPath
import re
import struct
import sys
import tempfile
from urllib.parse import quote

# Use the installed sibling scripts, never a module inside a scene.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review
import blind
import verify_dual
import final_zoom
import print_density

ROOT = HERE.parent
SCHEMA = 'cos-delivery-1'
MARK = '<!doctype html>\n<!-- cos-review-page:1 -->\n'
FIELDS = {
    'camera':'镜头', 'composition':'构图', 'construction':'结构', 'materials':'材质',
    'contact':'接触', 'lighting':'灯光', 'air':'空气感', 'output':'交付'
}
OMIT = {'psd':'接景 PSD', 'exr':'合成母版', 'masks':'选区', 'stereo':'视差',
        'clean':'净底', 'clay':'灰模', 'project':'工程', 'rig':'单灯实测',
        'revision':'局部修订', 'structure':'结构旁证', 'station':'站位'}
ERRORS = (ValueError, OSError, KeyError, TypeError, IndexError, ArithmeticError, AttributeError,
          struct.error, csv.Error, RuntimeError, AssertionError)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def text(val, label='内容'):
    need(isinstance(val, str) and val.strip() and val.strip() not in
         {'...', '待填', '待补', 'TBD', 'TODO', '示例'}, label + '未填写')
    return val.strip()


def num(val, label, low=-1e7, high=1e7):
    need(type(val) in (int, float) and math.isfinite(val) and low <= val <= high,
         label + ' 数值无效')
    return val


def vector(value, n, label, low=-1e7, high=1e7):
    need(isinstance(value, list) and len(value) == n, label + ' 维数不对')
    return [num(x, label, low, high) for x in value]


def plain(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      allow_nan=False)


def read_json(path):
    return blind.read(path)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def page_name(name):
    name = text(name, '项目名')
    need(not re.search(r'[\\/:*?"<>|\x00-\x1f]', name) and name not in ('.', '..'),
         '项目名不能包含路径或文件名保留字符')
    return name + '_审片.html'


def image_meta(path):
    # The original file, not its preview, determines size and bit depth.
    ext = path.suffix.lower()
    need(ext in ('.png', '.jpg', '.jpeg', '.webp'), '预览只接受 PNG、JPEG 或 WebP')
    if ext == '.png':
        info = verify_dual.png(path)
        w, h = info['size']
        with path.open('rb') as f:
            data = f.read(29)
        need(data[25] in (0, 2, 3, 4, 6), 'PNG 通道错误')
        bits = info['bits']
    else:
        from PIL import Image
        with Image.open(path) as im:
            need(im.format in ('JPEG','WEBP'), '图片格式不符')
            w, h = im.size
            im.verify()
        bits = 8
    need(0 < w <= 100000 and 0 < h <= 100000, '画幅无效')
    return [w, h], bits


def psd_meta(path):
    with path.open('rb') as f:
        raw = f.read(26)
    need(raw[:6] == b'8BPS\x00\x01' and len(raw) == 26, '无法识别 PSD 文件头')
    h, w, depth, mode = struct.unpack('>IIHH', raw[14:])
    need(mode == 3 and depth in (8,16,32) and path.stat().st_size > 64, 'PSD 色彩信息不完整')
    return [w,h], depth


def exr_meta(path):
    size = verify_dual.read_exr(path)
    # Inspect the first part's channels. A multipart EXR may have mixed formats.
    with path.open('rb') as f:
        f.seek(8)
        def word(stream):
            b = bytearray()
            while len(b) < 256:
                ch = stream.read(1)
                need(ch, 'EXR 头截断')
                if ch == b'\x00':
                    return bytes(b)
                b.extend(ch)
            raise ValueError('EXR 字段过长')
        for _ in range(4096):
            key = word(f)
            if not key:
                break
            kind = word(f)
            length = struct.unpack('<I',f.read(4))[0]
            if key == b'channels' and kind == b'chlist':
                need(0 < length < 8*1024*1024, 'EXR 通道表错误')
                end = f.tell()+length
                formats = set()
                while f.tell() < end and word(f):
                    formats.add(('UINT','HALF','FLOAT')[struct.unpack('<I',f.read(4))[0]])
                    f.seek(12,1)
                need(formats and f.tell() == end, 'EXR 通道表长度错误')
                return size, ' / '.join(sorted(formats))
            f.seek(length,1)
    raise ValueError('EXR 缺通道表')


class Page:
    def __init__(self, spec, root, out):
        self.j, self.root, self.out = spec, root.resolve(), out
        self.issues, self.files, self.cache, self.meta = [], {}, {}, {}
        self.block = set()
        self.data = {'images':{},'files':{},'print':{},'scores':{},'omitted':{},'masks':[],
                     'details':[], 'structure':[], 'viewNotes':{}, 'rig':None,
                     'station':None,'ue':None,'revision':None}
        self.size = None
        self.write_zoom = False

    def test(self, label, fn, *args):
        try:
            return fn(*args)
        except ERRORS + (ImportError,) as e:
            msg = str(e).replace(str(self.root), '.').replace(str(self.out.parent), '.')
            self.issues.append(label+' · '+(msg or '数据不完整')[:260])
            return None

    def path(self, raw, rel=None):
        name = text(raw, '文件路径').replace('\\','/')
        need(not PureWindowsPath(name).drive and not name.startswith('/') and ':' not in name
             and '\x00' not in name, '只允许交付目录内的相对文件')
        f = ((rel or self.root)/name).resolve()
        need(f.is_relative_to(self.root), '文件超出交付根目录')
        need(f not in self.block, '源文件不能引用生成中的页面或验收清单')
        need(f.is_file() and f.stat().st_size > 0, '文件不存在或为空 '+name)
        return f

    def url(self, f):
        return quote(Path(os.path.relpath(f, self.out.parent)).as_posix(), safe='/.-_~')

    def link(self, f):
        if f not in self.cache:
            key = f.relative_to(self.root).as_posix()
            self.files[key] = {'sha256':digest(f), 'bytes':f.stat().st_size}
            self.cache[f] = self.files[key]
        return self.url(f)

    def doc(self, path, rel=None):
        f = self.path(path,rel)
        self.link(f)
        return read_json(f)

    def picture(self, raw, rel=None, match=False, exactly=False):
        path = self.path(raw, rel)
        if path not in self.meta:
            self.meta[path] = image_meta(path)
        size, bits = self.meta[path]
        if self.size and exactly:
            need(size==self.size, '不是主图尺寸 '+path.name)
        if self.size and match:
            w,h = self.size
            need(abs(size[0]*h-size[1]*w) <= max(w,h), '画幅比例与主图不符 '+path.name)
        return dict(url=self.link(path),size=size,bits=bits)

    def pic(self, raw, preview=None, exact=False):
        d = self.picture(raw, match=True, exactly=exact)
        d['src'] = self.picture(preview,match=True)['url'] if preview else d['url']
        return d

    def key(self, name):
        return self.j['files'].get(name)

    def media(self):
        d = self.data
        imgs = d['images']
        take = [('final','成片'), ('clean','净底'), ('before','早期同机位'), ('clay','灰模'),
                ('left','左视图'), ('right','右视图')]
        for key,title in take:
            if ('stereo' if key in ('left','right') else key) in d['omitted']:
                continue
            preview = self.key({'final':'preview','clean':'clean_preview'}.get(key,''))
            pic = self.test(title,self.pic,self.key(key),preview,key=='clean')
            if not pic:
                continue
            imgs[key] = pic
            if key in ('final','clean'):
                measured = self.test(title+' 300 PPI', print_density.check, self.path(self.key(key)))
                if measured:
                    d['print'][key] = measured
            if key=='final':
                self.size = pic['size']
        if 'final' in imgs:
            for k in ('before','clean','clay'):
                if k in imgs and self.same(self.key('final'), self.key(k)):
                    self.issues.append('成片和 '+k+' 不能复用同一个文件内容')
        def settings():
            v = self.j['views']
            for k in ('before','clean','clay'):
                if k in imgs:
                    d['viewNotes'][k] = text(v.get(k),k+' 的拍摄说明')
            if 'stereo' not in d['omitted']:
                if 'left' in imgs and 'right' in imgs:
                    need(imgs['left']['size']==imgs['right']['size'] and
                         not self.same(self.key('left'),self.key('right')), '视差需两幅不同的等尺寸图')
                d['viewNotes'].update(parallax=text(v.get('parallax'),'视差观察'),
                    left_cm=num(v.get('left_cm'),'左移厘米',0.00001),
                    right_cm=num(v.get('right_cm'),'右移厘米',0.00001))
        self.test('视图说明',settings)
        for key in ('project','psd','exr','guide'):
            if key not in d['omitted']:
                d['files'][key] = self.test(OMIT.get(key,'交付说明'),self.asset,key)

    def same(self,a,b):
        return self.cache[self.path(a)]['sha256']==self.cache[self.path(b)]['sha256']

    def asset(self,key):
        f = self.path(self.key(key))
        desc = f.name
        if key=='project':
            with f.open('rb') as stream:
                magic = stream.read(12)
            need(f.suffix.lower()=='.blend' and f.stat().st_size>64 and
                 magic.startswith((b'BLENDER',bytes.fromhex('28b52ffd'),b'\x1f\x8b')), '工程文件头不符')
            desc = text(self.j.get('project_note') or f.name)
        elif key=='psd':
            size,bits = psd_meta(f)
            need(size==self.size, 'PSD 画幅与主图不同')
            info = self.doc(self.key('psd_info'))
            need([info['width'],info['height']]==size and info['depth']==bits,
                 '图层回读参数与 PSD 不符')
            measured = print_density.check(f)
            need('print' not in info or info['print']==measured, 'PSD 密度与图层记录不符')
            self.data['print']['psd'] = measured
            layers = info['layers']
            need(isinstance(layers,list) and layers,'无图层回读记录')
            self.data['layers'] = [dict(name=text(l['name']),visible=bool(l['visible'])) for l in layers]
            desc = f"{len(layers)} 层 · {info.get('color','RGB')} {bits} 位 · {measured['ppi']} PPI"
        elif key=='exr':
            size,fmt = exr_meta(f)
            need(size==self.size,'EXR 画幅与主图不同')
            desc = 'EXR · '+fmt.replace('FLOAT','32 位浮点').replace('HALF','16 位浮点')
        elif key=='guide':
            need(f.suffix.lower() in ('.md','.txt','.pdf','.html'), '交付说明文件类型不符')
        return dict(url=self.link(f), note=desc)


    def scored(self, raw, picture, label):
        sheet = self.path(raw)
        record = self.doc(raw)
        base = sheet.parent
        views = {k:self.path(record['views'][k],base) for k in review.VIEWS}
        need(views['whole']==picture,'评分原表的全图与本次文件不符')
        full = self.link(picture)
        need(record.get('render_sha256')==self.cache[picture]['sha256'],
             '评分原表的 SHA-256 与当前全图不符，请重审')
        ledger = self.path(record['assets_csv'],base)
        need(ledger.suffix.lower()=='.csv','台账应为 CSV')
        for p in views.values():
            self.link(p)
        need(len({self.cache[p]['sha256'] for p in views.values()})==len(views),
             '六个图证中有重复内容')
        with ledger.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                self.link(self.path(r.get('proof'),base))
        role={'成片':'final','净底':'clean','UE 复拍':'ue'}[label]
        result = review.check(record,base,role)
        auth=result['blind']
        need(auth['verified'],auth['reason'])
        parts = []
        points = 0
        for key, weight in review.WEIGHTS.items():
            row = record['scores'][key]
            value = num(row['rating'],FIELDS[key],0,10)
            points += weight*value
            parts.append(dict(label=FIELDS[key],weight=weight,score=value,
                reason=text(row['reason'],FIELDS[key]), proof=self.link(views[row['view']])))
        goal = max(auth['threshold'],self.data['target'],num(record.get('context',{}).get('user_floor',0),'门槛',0,10))
        passed = result['passed'] and points >= goal*100-1e-7 and all(v['score']>=goal for v in parts)
        if not passed:
            self.issues.append(label+' · '+('，'.join(result['issues'][:6]) or '加权分未达到本次门槛'))
        return dict(score=round(points/100,4),passed=passed,goal=goal,items=parts,blind=auth,
                    gates={k:record['gates'].get(k) is True for k in review.GATES},
                    note=text(record['iteration']), shot=text(record['camera_lock']),
                    url=self.link(sheet),ledger=self.link(ledger),assets=result['assets'],
                    full=full, before=self.link(views['before']),after=self.link(views['after']))

    def gallery(self):
        d = self.data
        def item(r,kind,base):
            name = text(r.get('name'),'标题')
            f = self.path(r.get('file'))
            pic = self.pic(r['file'],r.get('preview'),True) if kind=='masks' else self.picture(r['file'])
            if kind!='masks':
                pic['src'] = pic['url']
            need(all(it['url']!=pic['url'] and it['name']!=name for it in d[kind]),
                 '条目重名或重复文件 '+name)
            if kind=='details':
                rect = vector(r.get('rect'),4,'原寸裁片坐标',0)
                x,y,u,v = [int(a) for a in rect]
                need([x,y,u,v]==rect and 0<=x<u<=self.size[0] and 0<=y<v<=self.size[1]
                     and [u-x,v-y]==pic['size'] and pic['size']!=self.size,
                     name+' 裁片超出范围、使用了全图或尺寸不符')
                pic['rect'] = rect
                if base is not None:
                    import cv2, numpy as np
                    sample = cv2.imdecode(np.fromfile(f,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
                    need(sample is not None and sample.dtype==base.dtype and
                         np.array_equal(sample,base[y:v,x:u]), name+' 与主图对应区域像素不同')
                    pic['checked'] = True
            elif kind=='structure':
                need(f!=self.path(self.key('final')),'结构图不能用成片顶替')
            elif kind=='masks':
                need(f.suffix.lower()=='.png','交付选区须为 PNG')
                pic['print']=print_density.check(f)
                with f.open('rb') as stream:
                    need(stream.read(26)[25]==0,'独立选区应为灰度 PNG')
            d[kind].append(dict(name=name,**pic))

        for key,label in [('masks','独立选区'),('details','原尺寸细节'),('structure','侧视与俯视结构')]:
            if key in d['omitted']:
                continue
            base = None
            items = self.j.get(key)
            if not isinstance(items,list) or not items:
                self.issues.append(label+' · 尚无图证')
                continue
            if key=='details' and self.size and any(isinstance(o,dict) and o.get('file') for o in items):
                def pixels():
                    import cv2, numpy as np
                    a = cv2.imdecode(np.fromfile(self.path(self.key('final')),dtype=np.uint8),cv2.IMREAD_UNCHANGED)
                    need(a is not None,'无法读回成片')
                    return a
                base = self.test('原尺寸像素核验需要图像依赖',pixels)
            for i,row in enumerate(items):
                self.test(label+str(i+1),item,row,key,base)
            del base
        def change():
            r = self.j['revision']
            need('final' in d['scores'],'先补齐主图及有效评分原表')
            sheet = d['scores']['final']
            a,b = [self.picture(self.doc(self.key('review'))['views'][k],
                                self.path(self.key('review')).parent) for k in ('before','after')]
            need(a['size']==b['size'],'前后局部必须保持相同尺寸和相同取景')
            return dict(early=a['url'],late=b['url'],before=text(r.get('before'),'前版说明'),
                        after=text(r.get('after'),'新版说明'),note=text(r.get('note') or sheet['note']))
        if 'revision' not in d['omitted']:
            d['revision'] = self.test('改动对照',change)

    def placement(self):
        spec = self.j['station']
        camera_file = self.doc(spec['camera'])
        matches = [v for v in camera_file if v['frame']==spec['frame']]
        need(len(matches)==1,'相机回读中需要唯一匹配帧')
        shot = matches[0]
        cam = shot['camera']
        need(self.size==cam['size'],'摄影机读回画幅与成片不符')
        for k in ('position_m','right','forward','up'):
            vector(cam[k],3,k)
        vectors = [cam[k] for k in ('right','forward','up')]
        for i,v in enumerate(vectors):
            need(abs(math.hypot(*v)-1)<1e-4,'相机轴长度无效')
            for u in vectors[:i]:
                need(abs(sum(a*b for a,b in zip(v,u)))<1e-4,'相机轴不正交')
        for k in ('focal_mm','sensor_mm'):
            num(cam[k],k,.001)
        vector(cam['center_px'],2,'主点')
        cam = {k:cam[k] for k in ('position_m','right','forward','up','size','focal_mm','sensor_mm','center_px')}
        aperture = num(shot['aperture'],'光圈',.01)
        height = num(spec['height_cm'],'身高',1,1000)
        lo,hi = vector(spec['range_cm'],2,'身高范围',1,1000)
        need(lo<=height<=hi and all(type(a)==int for a in (lo,hi,height)),'身高应为范围内的整数厘米')
        side = num(spec.get('side_cm'),'横移限幅',0)
        need(math.hypot(*cam['right'][:2])>1e-6,'相机横轴无水平分量')
        rows = []
        sources = {}
        def compare(pt, meas):
            expected = verify_dual.project(cam,pt)
            need(math.dist(expected,vector(meas[:2],2,'投影'))<=.75,'脚点或头顶投影与相机不符')
            return expected
        seen = set()
        for record in spec['rows']:
            z = num(record['depth_cm'],'前后距离')
            need(z not in seen,'前后距离不能重复')
            seen.add(z)
            source = text(record['source'],'站位数据')
            if source not in sources:
                sources[source] = self.doc(source)
            grid = sources[source]
            positions = []
            if 'samples' in grid:
                need(grid['frame_px']==self.size and grid['frame']==shot['frame']
                     and grid['camera']==shot['name'],'站位网格与机位或帧不符')
                raw = [(s['offset_cm'],[s['y'],s['x'],s['z']],s['ground'],s['heights_cm'])
                       for s in grid['samples'] if s.get('foot_in_frame',True)]
            else:
                # Optional measured support map. Absolute Blender X,Y in centimetres.
                raw = [(s['x_cm'],[s['y_cm']/100,s['x_cm']/100,s['z_m']],s['foot'],s['heads'])
                       for s in grid['stations'] if s['ok'] is True and s['y_cm']==z]
            for x,point,foot,heads in raw:
                if abs(num(x,'横向偏移'))>side:
                    continue
                vector(point,3,'落点')
                u,v = compare(point,foot)
                if not (0<=u<self.size[0] and 0<=v<self.size[1]):
                    continue
                key = min(heads,key=lambda s:abs(int(s)-height))
                compare([*point[:2],point[2]+int(key)/100],heads[key])
                positions.append([x,*point])
            need(positions and len({s[0]for s in positions})==len(positions),'站位空缺或重复')
            rows.append(dict(depth=z,points=sorted(positions),label=record.get('name') or ''))
        rows.sort(key=lambda v:v['depth'])
        middle = next((r for r in rows if r['depth']==0),None)
        need(middle and any(p[0]==0 for p in middle['points']),'缺少零偏移的中心脚点')
        zero = next(p[1:]for p in middle['points']if p[0]==0)
        top = verify_dual.project(cam,[*zero[:2],zero[2]+height/100])
        need(0<=top[0]<self.size[0] and 0<=top[1]<self.size[1],'所选中心身高头顶出框')
        risks = []
        for risk in spec.get('risks',[]):
            name = text(risk['mask'],'遮挡选区名')
            need(any(m['name']==name for m in self.data['masks']),'遮挡选区不存在 '+name)
            depth,a,b = [num(risk[k],k) for k in ('depth_cm','min_cm','max_cm')]
            need(a<=b and depth in seen,'遮挡范围错误')
            band = vector(risk['band_m'],2,'遮挡包络高度',0)
            need(band[1]>band[0],'包络高度颠倒')
            risks.append(dict(depth=depth,start=a,end=b,name=name,band=band,
                              width=num(risk['width_m'],'遮挡包络宽度',.001),note=text(risk['note'])))
        return dict(camera=cam, name=text(shot['name']),frame=shot['frame'], aperture=aperture,
            rows=rows,origin=zero,lo=lo,hi=hi,height=height,risks=risks,note=text(spec['note'],'站位与遮挡说明'),
            radius=num(spec['radius_cm'],'地面圈',.1)/100, span=num(spec['span_m'],'展幅',.01),
            spanZ=num(spec['span_at_m'],'展幅高度',0), source=self.url(self.path(spec['camera'])))


    def rig(self):
        from light_delta import response
        cfg = self.j['lights']
        h = num(cfg['target_m'],'测光高度',0)
        reach = num(cfg['studio_m'],'灯距',.01)
        lights = []
        pos = self.data.get('station')
        seen = set()
        for lamp in cfg['items']:
            role = lamp['role']
            need(role in ('key','rim','fill','other'),'灯光角色未知')
            shape = lamp.get('shape','')
            sun = shape=='sun'
            if sun:
                vec = vector(lamp['toward'],3,'指向太阳方向')
                need(abs(math.hypot(*vec)-1)<.0001 and vec[2]>0,'太阳方向必须向上且归一化')
                xyz = None
                sizes = []
            else:
                xyz = vector(lamp.get('xyz_m'),3,'灯心坐标')
                vec = [xyz[0],xyz[1],xyz[2]-h]
                sizes = lamp.get('size_m',[])
                need(shape in ('disk','rectangle','point','sphere','square'), '灯面形状未知')
                sizes = vector(sizes,2 if shape=='rectangle' else 0 if shape=='point' else 1,'灯面尺寸',.00001)
            length = math.hypot(*vec)
            need(length>.00001,'灯与测量点重合')
            q = reach/length
            close = [vec[0]*q,vec[1]*q,h+vec[2]*q]
            dim = [x*q for x in sizes]
            if sun:
                dim = [2*reach*math.tan(math.radians(num(lamp['angle_deg'],'太阳角直径',.00001,179))/2)]
            obj = dict(title=text(lamp['title']),role=role,shape=shape,xyz=xyz,
                       size=sizes,near=close,nearSize=dim,
                       elevation=math.degrees(math.atan2(vec[2],math.hypot(*vec[:2]))),
                       azimuth=math.degrees(math.atan2(vec[0],-vec[1])) if math.hypot(*vec[:2])>1e-7 else None)
            if 'rig' not in self.data['omitted']:
                report = self.doc(lamp['probe'])
                need(report['schema']=='cos-response-1','单灯测光格式错误')
                need(abs(report['height_m']-h)<.001,'测量高度不一致')
                if pos:
                    need(report['camera']==pos['name'],'单灯测量使用了不同机位')
                    y,x,z = pos['origin']
                    need(math.dist(vector(report['foot_m'],3,'测量脚点'),[x,y,z])<.002,'单灯测量脚点不一致')
                need(report['lamp'] not in seen,'重复使用同一灯光的测量')
                seen.add(report['lamp'])
                tap = lamp['tap']
                sample = report['samples'][tap]
                actual = response(*vector(sample['y'],3,'亮度',1e-15),report['margin_ev'],report['repeat_limit_ev'])
                need(abs(actual['change_ev']-sample['change_ev'])<.0001 and actual['state']==sample['state'],
                     '单灯拍摄读数与报告不一致')
                if actual['state']=='repeat_unstable':
                    self.issues.append(obj['title']+' · 复拍波动超过限制，请复测')
                obj.update(ev=actual['change_ev'],spread=actual['repeat_spread_ev'],tap=tap,
                           state=actual['state'],probe=self.url(self.path(lamp['probe'])),lamp=report['lamp'])
            lights.append(obj)
        need(lights,'还没有灯位数据')
        proof = self.link(self.path(cfg['proof'])) if cfg.get('proof') else None
        return dict(items=lights,target=h,studio=reach,note=text(cfg['note'],'接光建议'),proof=proof)


    def detail_report(self):
        import detail_gate
        raw=self.key('detail')
        proof=self.path(raw)
        need(proof.name=='check.json','逐区记录应指向检查目录中的 check.json')
        folder=proof.parent
        project=self.path(self.key('project'))
        evidence=self.doc(raw)
        verified=detail_gate.verify(folder,project,archive=True)
        page=self.path('detail.html',folder)
        page_hash=evidence.pop('html_sha256',None)
        need(verified==evidence and verified['passed'] is True,'请复核分区和逐物件评分')
        need(verified['camera']['size']==self.size,'正式画幅与分区不一致')
        need(self.key('gpu'),'请关联本帧的正式设备报告')
        device=self.doc(self.key('gpu'))
        need(device.get('detail_check')==verified and device['selected']['frame']==verified['camera']['frame'],
             '正式出图使用了另一份审片记录或帧号')
        if page_hash:
            need(digest(page)==page_hash,'逐区审片页已改动，请重新核验')
        else:
            need(not (self.doc('tiles.json',folder)).get('inventory_sha256'),
                 '核验记录缺少逐区页面校验值')
        self.link(page)
        for key in ('tiles.json','review.json','subjects.json'):self.link(self.path(key,folder))
        for v in self.doc('tiles.json',folder)['rows']:self.link(self.path(v['file'],folder))
        for v in self.doc('review.json',folder).get('proof',{}).values():
            self.link(self.path(v['file'],folder))
        if self.key('clean_gpu'):
            alt=self.doc(self.key('clean_gpu'))
            need(alt.get('detail_check')==verified and alt['selected']['frame']==verified['camera']['frame'],
                 '净底与主图必须共用已验收的镜头和工程')
        return dict(url=self.url(page),review=self.url(proof),count=verified['objects'],
                    low=verified['minimum_passed'],limit=verified['threshold'],blind=verified['blind'])

    def cycles_report(self, role):
        # Match the delivered file, not a probe pass or an old JPG preview.
        asset = self.key(role)
        if not asset:
            return None
        target = self.path(asset)
        name = 'gpu' if role=='final' else 'clean_gpu'
        explicit = self.key(name)
        paths = [target]
        if role=='final' and self.key('exr') and self.data['files'].get('exr'):
            paths.append(self.path(self.key('exr')))
        if not explicit:
            for item in paths:
                if item.parent.name.startswith('still-'):
                    candidate = item.parent.parent/'gpu.json'
                    if candidate.is_file() and candidate.resolve().is_relative_to(self.root):
                        explicit = candidate.relative_to(self.root).as_posix()
                        break
        if not explicit:
            return None  # Legacy and externally rendered scenes stay reviewable.
        raw = self.doc(explicit)
        need(raw.get('schema')=='cos-cycles-device-1' and raw.get('action')=='render'
             and raw.get('task')=='still' and raw.get('status')=='ok','需要正式静帧的设备报告')
        row = raw['selected']
        attempts = raw['attempts']
        need(row and row.get('ok') is True and len(attempts)>=2 and attempts[-1]==row
             and re.fullmatch(r'still-[0-9]+',row['label']) and row['exit']==0,'没有成功的正式静帧')
        probe = attempts[-2]
        need(probe.get('ok') is True and probe['exit']==0 and
             probe['label']==row['label'].replace('still-','probe-',1) and
             all(row[k]==probe[k] for k in ('name','backend','slot','rt')),
             '试渲和正式帧的设备记录不一致')
        matched = next((path for path in paths if self.cache[path]['sha256']==row['sha256']),None)
        need(matched and row['size']==self.size,'设备报告与本次原图或母版不符')
        driver = row['backend']
        hw = row.get('hardware_rt')
        need(driver in ('OPTIX','HIP','CUDA','ONEAPI','METAL','CPU') and
             (hw is None or type(hw)is bool),'设备类型或硬件光追标记不明')
        need(not hw or driver not in ('CUDA','CPU'),'CPU 或 CUDA 不能标为硬件光追')
        need(row.get('rt') is (hw is True) and (not hw or probe.get('hardware_rt') is True)
             and (driver!='OPTIX' or hw is True) and (driver!='CPU' or hw is False) and
             row.get('reason')==('hardware_trace' if hw else 'cpu_trace' if driver=='CPU' else 'gpu_trace'),
             '设备报告状态矛盾')
        mode = raw['mode']
        need(mode=='auto' or (mode=='cpu' and driver=='CPU') or (mode=='rt' and hw is True)
             or (mode=='gpu' and driver!='CPU' and not hw),'选用的设备不符合指定模式')
        failed = [a['reason'] for a in attempts if not a.get('ok')]
        need(raw['fallback'] is (bool(failed) or (mode=='auto' and driver=='CPU')),
             '回退标记与尝试记录不符')
        note = ''
        if failed:
            note = {'memory':'前一设备内存不足','device':'前一设备不可用','timeout':'试渲超时',
                    'rt_not_confirmed':'前一设备未证实硬件光追'}.get(failed[-1],'前一尝试未通过')
        elif mode=='auto' and driver=='CPU':
            note = '显卡未通过筛选' if raw.get('devices') else '未检出可用显卡'
        elif mode=='auto' and hw is not True:
            note = '未检出可用的硬件光追路径'
        return dict(name=text(row['name']),backend=driver,hw=hw,requested=mode,note=note,
                    fallback=bool(raw['fallback']),blender=raw.get('blender',''),
                    source='合成母版' if matched!=target else '成片' if role=='final' else '净底',
                    url=self.url(self.path(explicit)))

    def ue_report(self,linked):
        log=linked['log_ue'].read_text('utf-8-sig',errors='replace')
        rows=re.findall(r'LogPython:\s+PAIR DEVICE (\{[^\r\n]+\})',log)
        if not rows:
            return None
        need(len(rows)==1,'请使用本次唯一的 UE 出片日志')
        data=json.loads(rows[0])
        cap=data['capability']
        mode=data['selected']
        need(data['schema']=='cos-ue-device-1' and mode in ('PathTracer','Deferred') and
             'PAIR START '+data['take']+' '+mode+' ' in log and 'PAIR QUEUE END True' in log,
             'UE 设备记录与实际拍摄不一致')
        expect = 'MoviePipelineDeferredPass_PathTracer' if mode=='PathTracer' else 'MoviePipelineDeferredPassBase'
        passes = re.findall(r'LogPython:\s+PAIR PASS (\S+)',log)
        need(passes==[expect] and data['requested'] in ('Auto',mode),'UE 渲染通道不匹配')
        need(mode!='PathTracer' or (cap.get('ready') is True and not cap.get('blocked')),
             'UE 路径追踪状态未确认')
        return dict(mode=mode,adapter=cap.get('adapter') or '设备名未回读',
                    rhi=cap.get('rhi',''),requested=data['requested'])

    def unreal(self, cfg):
        path = self.path(cfg.get('manifest'))
        job = self.doc(cfg['manifest'])
        linked = {}
        for key in ('project_blender','project_ue','render_blender','render_ue',
                    'master_ue','level','sequence','log_ue'):
            linked[key] = self.path(job[key],path.parent)
            self.link(linked[key])
        need(linked['render_blender']==self.path(self.key('final')) and
             linked['project_blender']==self.path(self.key('project')), '复拍工程或主图与交付不匹配')
        result = verify_dual.verify(path)
        self.data['print']['ue'] = result['files']['render_ue']['print']
        self.data['scores']['ue'] = self.scored(cfg['review'],linked['render_ue'],'UE 复拍')
        return dict(device=self.ue_report(linked),project=self.url(linked['project_ue']),render=self.url(linked['render_ue']),
                    log=self.url(linked['log_ue']),master=self.url(linked['master_ue']),
                    comparison=result['camera_check'],note=text(cfg.get('observation'),'同机位差异'))

    def collect(self):
        j,d = self.j,self.data
        need(j.get('schema')==SCHEMA,'请使用本版 delivery.json 模板')
        for k,label in [('name','项目名'),('edition','版本'),('shot','镜头'),('engine','渲染器'),
                        ('caption','成片说明'),('composition','构图说明'),('composite','接景操作'),('limits','限制与待核对项')]:
            d[k] = self.test(label,text,j.get(k),label) or ''
        d['subtitle'] = j.get('subtitle') or ''
        need(j.get('scope') in ('stage','scene'),'scope 只接受 stage 或 scene')
        d['target'] = self.test('目标',num,j.get('target',9),'加权门槛',9,10) or 9
        if j.get('scope')!='scene':
            self.issues.append('阶段交付 · 本次未按完整场景验收')
        for key,why in j.get('excluded',{}).items():
            need(key in OMIT,'不能排除 '+key)
            d['omitted'][key] = OMIT[key]+' · '+text(why,'范围排除原因')
        self.media()
        for role,label,field in [('final','成片','review'),('clean','净底','clean_review')]:
            if role in d['omitted'] or role not in d['images']:
                continue
            result = self.test(label+'渲染设备',self.cycles_report,role)
            if result:
                d.setdefault('equipment',{})[role]=result
            grade = self.test(label+'审片', self.scored, self.key(field),self.path(self.key(role)),label)
            if grade:
                d['scores'][role] = grade
        if j.get('scope')=='scene' and not self.key('detail'):
            self.issues.append('场景不能跳过出片前独立盲审')
        if self.key('detail') or ('detail' in j.get('files',{}) and 'final' in d['images'] and 'project' not in d['omitted']):
            d['detail_review']=self.test('逐区审片',self.detail_report)
        self.gallery()
        if 'station' not in d['omitted']:
            d['station'] = self.test('站位投影',self.placement)
        if 'rig' not in d['omitted'] or any(x.get('title') for x in j.get('lights',{}).get('items',[])):
            d['rig'] = self.test('灯光',self.rig)
        cfg = j.get('ue',{})
        d['dual'] = cfg.get('requested') is True
        if type(cfg.get('requested')) is not bool:
            self.issues.append('请明确是否安排 UE5 复拍')
        if d['dual']:
            d['ue'] = self.test('UE5 复拍', self.unreal, cfg)
        if 'final' in d['images']:
            grid=self.test('全图 16 处放大精修',final_zoom.generate,self,self.write_zoom)
            d['zoom']=grid
            if grid and not grid['passed']:
                missing=[it['id']for it in grid['rows']if not it['ok']]
                if not grid['blind']['passed']:self.issues.append(grid['blind']['reason'])
                self.issues.append('放大精修仍需复核 · '+('、'.join(missing) or '请填写审片人及限制')+' · '+grid['relative'])
        evidence={'detail':(d.get('detail_review') or {}).get('blind')}
        for k in ('final','clean','ue'):
            if k=='final' or k=='clean' and 'clean' not in d['omitted'] or k=='ue' and d['dual']:
                evidence[k]=(d['scores'].get(k) or {}).get('blind')
        evidence['zoom']=(d.get('zoom') or {}).get('blind')
        d['blind']={key:blind.photos_for_page(v) for key,v in evidence.items()}
        if j.get('scope')=='scene':
            for key,v in evidence.items():
                if not v or not v.get('verified') or not v.get('passed') or v['minimum']<d['target']:
                    self.issues.append('独立盲审尚未满足交付要求 · '+key)
        return d

    def render(self, report, ref):
        self.block = {self.out.resolve(),report.resolve(),ref.resolve()}
        need(self.j.get('schema')==SCHEMA,'请使用本版 delivery.json 模板')
        self.test('交付数据',self.collect)
        d = self.data
        if self.j.get('scope')=='scene' and not d.get('blind'):
            self.issues.append('缺少独立盲审数据')
        d['errors'] = list(dict.fromkeys(self.issues))
        d['status'] = ('阶段页' if self.j.get('scope')=='stage' else '待补证' if self.issues
                       else '按约定范围核验' if d['omitted'] else '资料已核验')
        d['audit'] = self.url(report)
        # Escape JSON for an inert script element and insert it only once.
        payload = plain(d).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
        template = (ROOT/'assets/review.html').read_text('utf-8')
        need(template.count('@@DATA@@')==1,'审片模板标记错误')
        title = html.escape(str(d.get('name') or '项目')+' · 空景审片')
        document = MARK+template.replace('@@TITLE@@',title).replace('@@DATA@@',payload)
        data = document.encode('utf-8')
        summary = dict(schema=SCHEMA, status=d['status'],passed=not self.issues,
                       scope=self.j.get('scope'),name=d.get('name'),edition=d.get('edition'),shot=d.get('shot'),
                       engine=d.get('engine'),ue_requested=d.get('dual'),excluded=d['omitted'],
                       print=d['print'],zoom=final_zoom.report(d.get('zoom')),
                       detail_review=d.get('detail_review'),render_devices=d.get('equipment',{}),ue_device=(d.get('ue') or {}).get('device'),
                       errors=d['errors'],page=self.out.name,html_sha256=hashlib.sha256(data).hexdigest(),
                       input_sha256=digest(ref),scores={k:{t:v[t] for t in ('score','passed','goal','assets')}
                                                    for k,v in d['scores'].items()},
                       counts={k:len(d[k])for k in ('masks','structure','details')},files=self.files,
                       blind={k:{a:v.get(a) for a in ('case','reviewer','run','verified','passed','count','minimum','threshold')}
                              if v else None for k,v in d.get('blind',{}).items()},
                       limits='独立审片负责视觉判断，程序核实签发身份、图证、版本和扣分。')
        raw = json.dumps(summary,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)
        return data,(raw+'\n').encode('utf-8'),summary


def atomic(path,data):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='wb') as f:
            tmp = Path(f.name)
            f.write(data)
        tmp.replace(path)
    finally:
        if tmp and tmp.exists():
            tmp.unlink()


def execute(action,cfg,base,name,spec):
    init=action=='init'
    need(name.suffix.lower()=='.html' and not name.is_symlink(),'请选择独立的 HTML 文件')
    out = name.resolve()
    report = out.with_name(out.stem+'_核验.json')
    need(not report.is_symlink() and cfg not in (report,out),'输出和输入路径冲突')
    need(not any(f.is_relative_to(ROOT) for f in (out,report,cfg)), '工程和审片页应在技能包外')
    if init:
        need(not any(p.exists() for p in (cfg,out,report)), '同名清单或页面已存在，请沿用 build 或新建版本目录')
        base.mkdir(parents=True,exist_ok=True)
        with cfg.open('x',encoding='utf8') as f:
            json.dump(spec,f,ensure_ascii=False,indent=2)
            f.write('\n')
    need(base.is_dir(),'找不到交付根目录')
    page = Page(spec,base,out)
    page.write_zoom=action=='build'
    if action=='zoom':
        page.block={out,report,cfg}
        need(spec.get('schema')==SCHEMA,'请使用本版审片清单')
        result=final_zoom.generate(page,True)
        return 0, result, out, report
    data,raw,summary = page.render(report,cfg)
    if action=='check':
        stale = [f.name for f,payload in [(out,data),(report,raw)] if not f.is_file() or f.read_bytes()!=payload]
        if stale:
            print('CHECK_FAILED · 页面或核验记录缺失、过期或被改写。重新生成并复查。',*stale)
            return 2,summary,out,report
    else:
        if out.exists():
            with out.open('rb') as f:
                need(f.read(len(MARK))==MARK.encode('ascii'),'拒绝覆盖其他页面，另选目录或 --out')
            need(report.is_file(),'原页面核验记录缺失，请保留旧文件并指定新的 --out')
        if report.exists():
            prev = read_json(report)
            need(prev.get('schema')==SCHEMA and prev.get('page')==out.name and
                 prev.get('name')==spec['name'] and prev.get('edition')==spec['edition'] and
                 prev.get('shot')==spec['shot'],'保留其他项目、版本或镜头，请换输出目录')
            need(not out.exists() or digest(out)==prev['html_sha256'],'页面已手动更改，请保留它并换输出名')
        out.parent.mkdir(parents=True,exist_ok=True)
        atomic(out,data)
        atomic(report,raw)
        need(out.read_bytes()==data and report.read_bytes()==raw, '审片文件读回不一致')
    return (0 if init or summary['passed'] else 2),summary,out,report



def refresh_for_sheet(record, manifest=None):
    """A standalone review command must leave a page, even for an old project."""
    record = record.resolve()
    base = record.parent
    need(not record.is_relative_to(ROOT), '技能模板不能充当项目原表，请先复制到项目')
    if manifest is None:
        for parent in list(record.parents)[:4]:
            candidate = parent/'审片清单.json'
            if candidate.is_file() and not candidate.is_symlink():
                manifest = candidate
                break
    if manifest is None:
        if base.name.lower() in ('04_审片','审片','review','reviews'):
            base = base.parent
        need(base.parent != base and base != Path.home().resolve(), '请先在项目目录初始化审片清单')
        cfg = base/'审片清单.json'
        name = base/page_name(base.name)
        need(not any(p.exists() for p in (cfg,name,name.with_name(name.stem+'_核验.json'))),
             '已存在同名文件，保留原页并为本版初始化独立目录')
        spec = read_json(ROOT/'templates/delivery.json')
        spec.update(name=base.name,edition='V01',shot='主机位')
        spec['files']['review'] = record.relative_to(base).as_posix()
        first = read_json(record)
        raw = (first.get('views') or {}).get('whole')
        if isinstance(raw,str) and raw.strip():
            path = (record.parent/raw).resolve()
            if path.is_file() and path.is_relative_to(base):
                spec['files']['final'] = path.relative_to(base).as_posix()
        with cfg.open('x',encoding='utf8') as f:
            json.dump(spec,f,ensure_ascii=False,indent=2)
            f.write('\n')
    else:
        cfg = manifest.resolve()
        spec = read_json(cfg)
        base = cfg.parent
        name = base/page_name(spec['name'])
        need(record.is_relative_to(base),'审片表不在清单对应的交付目录')
    code, result, out, report = execute('build',cfg,base,name,spec)
    refs = [spec['files'].get('review'),spec['files'].get('clean_review')]
    if spec.get('ue',{}).get('requested') is True:
        refs.append(spec['ue'].get('review'))
    linked = any(isinstance(x,str) and x and (base/x).resolve()==record for x in refs)
    issues = list(result['errors'])
    if not linked:
        issues.append('请在审片清单中关联本次评分原表')
    return dict(passed=code==0 and linked, html=str(out),manifest=str(cfg),report=str(report),
                status=result['status'] if linked else '本表未绑定',issues=issues)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_subparsers(dest='action',required=True)
    p = modes.add_parser('init',help='Create a new project checklist and a provisional HTML page')
    p.add_argument('directory',type=Path)
    p.add_argument('--name')
    p.add_argument('--edition',default='V01')
    p.add_argument('--shot',default='主机位')
    for mode in ('build','check','zoom'):
        q = modes.add_parser(mode)
        q.add_argument('manifest',type=Path)
        q.add_argument('--root',type=Path,help='Root for evidence paths, defaults to manifest directory')
        q.add_argument('--out',type=Path,help='HTML path, defaults to the project root')
    a = ap.parse_args(argv)
    init = a.action=='init'
    if init:
        base = a.directory.resolve()
        cfg = base/'审片清单.json'
        spec = read_json(ROOT/'templates/delivery.json')
        spec.update(name=a.name or base.name,edition=a.edition,shot=a.shot)
        name = base/page_name(spec['name'])
    else:
        cfg = a.manifest.resolve()
        spec = read_json(cfg)
        base = (a.root or cfg.parent).resolve()
        name = a.out.absolute() if a.out else base/page_name(spec['name'])
    code,summary,out,report = execute(a.action,cfg,base,name,spec)
    if a.action=='zoom':
        print('ZOOM_READY',base/summary['relative'])
        print('CROPS',summary['files'],'REVIEWED',summary['done'],'/16')
        return code
    if a.action=='check' and code==2 and summary['passed']:
        return code
    print('PAGE_INIT' if init else 'PAGE_OK' if summary['passed'] else 'PAGE_INCOMPLETE',out)
    print('CHECKLIST',cfg,'\nREPORT',report)
    if summary.get('zoom'):
        print('ZOOM_SHEET',base/summary['zoom']['relative'])
    for issue in summary['errors']:
        print(' -',issue)
    return code


if __name__=='__main__':
    import sys
    if hasattr(sys.stdout,'reconfigure') and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding='utf-8')
    try:
        raise SystemExit(main())
    except ERRORS + (ImportError,) as exc:
        print('PAGE_ERROR',str(exc),file=sys.stderr)
        raise SystemExit(1)
