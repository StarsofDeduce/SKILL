"""Evidence-based deductions. The judge records observations, never numbers."""
from pathlib import Path
import hashlib
import json
import math
import re
import unicodedata

BANK = Path(__file__).resolve().parents[1] / 'assets' / 'photo-bench'
BANK_SHA = 'dac43c8d16ca9846152bbfb3b5c6d793a4233f1a3e33799c2d273c3b38dbc595'
PROTOCOL = 'cos-blind-1'
WEIGHTS = dict(camera=15, composition=10, construction=15, materials=20,
               contact=12, lighting=15, air=5, output=8)
LOCAL = ('placement', 'geometry', 'surface', 'wear')
AXES = ('light', 'surface', 'depth')
# Scores are computed in tenths; no individual dimension can be rescued by a mean.
COST = {'trace': 2, 'local': 6, 'obvious': 12, 'critical': 30}
# A single problem has one primary cause and location. It is not charged twice per row.
RULES = {
 'CAM': ('camera','placement','镜头、视高、焦点或透视偏离'),
 'LAY': ('composition','placement','视线冲突、主体留位或前后遮挡不合理'),
 'SUP': ('contact','placement','支承、落脚、埋深或接触阴影不符'),
 'GEO': ('construction','geometry','厚度、断面、倒角、构造或轮廓不成立'),
 'REP': ('construction','geometry','实例重复、接缝、形体尺度或简化暴露'),
 'MAT': ('materials','surface','平铺、材质尺度、反射、粗糙度或法线不符'),
 'AGE': ('materials','wear','缺少接触磨损、氧化成因错误或全表面同样脏'),
 'LIT': ('lighting','surface','投影方向、反光形状、明暗衰减或站位受光矛盾'),
 'AIR': ('air','surface','雾层、远近对比、景深过渡或轮廓吞没不合理'),
 'OUT': ('output','surface','噪点、重影、色带、抹纹、白边或图层错位'),
}
SEVERITIES = {
 'trace': '仅在原寸放大时可辨认的微小偏差，未损害轮廓和接景。',
 'local': '原寸下明确可见的局部偏差，整幅自然观看时不抢眼。',
 'obvious': '整幅可见，或主体/人物落点出现明显破绽。必须返修。',
 'critical': '关键结构悬空穿模、镜头错误或接景不可用。强制退回。',
}
GRID = tuple(s+str(n) for s in 'ABCD' for n in range(1,5))
def require(value, message):
    if not value:
        raise ValueError(message)

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',',':'),
                      allow_nan=False).encode('utf-8')

def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def file_hash(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def read(p):
    def unique(pairs):
        obj = {}
        for k,v in pairs:
            require(k not in obj, '重复字段 '+k)
            obj[k] = v
        return obj
    def invalid(s):
        raise ValueError('非法数字 '+s)
    return json.loads(Path(p).read_text('utf-8-sig'), object_pairs_hook=unique, parse_constant=invalid)

def catalog(root=BANK):
    f = root/'index.json'
    require(f.resolve()==f and file_hash(f)==BANK_SHA, '摄影基准索引缺失或已改变')
    photos = read(f)['photos']
    result = {}
    for row in photos:
        p = root/row['file']
        require(p.resolve()==p and p.parent==root and p.name==row['id']+'.jpg'
                and file_hash(p)==row['sha256'], '摄影基准已变化 '+row['id'])
        result[row['id']] = row
    require(len(result)==len(photos)==28,'摄影基准库不完整')
    return result

def clean_text(s):
    if not isinstance(s,str):
        return ''
    return ''.join(c for c in unicodedata.normalize('NFKC', s).casefold() if c.isalpha())

def detail(s, label, least=6):
    t = clean_text(s)
    require(len(t)>=least and len(s)<=1200 and len(set(t))>=min(4,least) and
            not any(w in t for w in ('placeholder','loremipsum','待补充','待填写','待审核','todo','未观察','自动填充')),
            '请给出可定位的具体观察 · '+label)
    return t

def alias(s):
    require(isinstance(s,str) and re.fullmatch(r'[a-z][a-z0-9_-]{2,47}',s) is not None,
            '请使用不含个人资料的英文小写审片代号')
    return s

def exact(obj, keys, why):
    require(type(obj) is dict and set(obj)==set(keys), why+' · 字段缺失或出现额外字段，禁止手填分数')

def rulebook():
    return dict(version=PROTOCOL, bank=BANK_SHA, weights=WEIGHTS, local=LOCAL, rules=RULES,
                cost_tenths=COST, severity=SEVERITIES, single_view_ceiling=9.5,
                axes=AXES, extra='无有效异图复核时单项最高 9.5。每条问题按十分制累扣，最低 0。')

def empty_answer(manifest):
    return dict(schema=PROTOCOL, case=fingerprint(manifest), reviewer='', run='', limits='',
                comparisons={axis:dict(photo='',evidence='',where='',observed='',difference='')
                             for axis in AXES},
                rows=[dict(id=r['id'], evidence='', where='', observations={k:'' for k in r['fields']},
                           second=None, findings=[], unresolved=[]) for r in manifest['subjects']])

def unique_note(seen, v, why):
    # Remove predictable case labels as well as counters when looking for boilerplate.
    require(v not in seen, '不可复用相同观察 · '+why)
    seen.add(v)

def evaluate(manifest, answer, photos):
    exact(answer, ('schema','case','reviewer','run','limits','comparisons','rows'),'判读表')
    require(answer['schema']==PROTOCOL and answer['case']==fingerprint(manifest),'盲审包与回件不匹配')
    alias(answer['reviewer'])
    require(isinstance(answer['run'],str) and re.fullmatch(r'[a-zA-Z0-9_-]{6,96}',answer['run']),
            '缺少独立会话编号')
    detail(answer['limits'],'局限或可见范围')
    comps = answer['comparisons']
    exact(comps, AXES, '三项实拍对照')
    evidence = manifest['images']
    chosen, statements = set(), set()
    for a,v in comps.items():
        exact(v,('photo','evidence','where','observed','difference'),a)
        name = v['photo']
        require(name in photos and a in photos[name]['axes'] and name not in chosen, '需按用途选不同的实拍基准 · '+a)
        chosen.add(name)
        require(v['evidence'] in evidence and v['evidence']!='target','实拍对照未关联当前画面 '+a)
        detail(v['where'],a+' 位置',2)
        for key in ('observed','difference'):
            unique_note(statements,detail(v[key],a,8),a)
    expected = manifest['subjects']
    require(isinstance(answer['rows'],list) and len(answer['rows'])==len(expected)>0,'缺少盲审条目')
    seen, observations, decisions, errors, deductions = set(),set(),[],[],[]
    for slot,row in zip(expected,answer['rows'],strict=True):
        code=slot['id']
        exact(row,('id','evidence','where','observations','second','findings','unresolved'),code)
        require(row['id']==code and code not in seen, '盲审条目编号错位或重复 '+code)
        seen.add(code)
        ev=row['evidence']
        require(ev in slot['proof'] and ev in evidence, '图证与检查对象无关 '+code)
        detail(row['where'],code+' 位置',2)
        notes=row['observations']
        exact(notes,slot['fields'],code)
        texts=[detail(notes[k],code+' '+k,6) for k in slot['fields']]
        require(len(set(texts))==len(texts), '不同维度不得使用同一评语 '+code)
        unique_note(observations, '|'.join(texts), code)
        cap=95
        if row['second'] is not None:
            again=row['second']
            exact(again,('evidence','reason'),code)
            other=again['evidence']
            require(other in slot['cross'] and other in evidence and
                    evidence[other]['sha256']!=evidence[ev]['sha256'], '十分需要第二份不同图证 '+code)
            unique_note(statements, detail(again['reason'],code+' 二次复核依据',12),code)
            cap=100
        scores={k:100 for k in slot['fields']}
        require(type(row['unresolved']) is list and type(row['findings']) is list,'待修项和扣分明细应为数组')
        for problem in row['unresolved']:
            detail(problem,code+' 待处理问题')
            errors.append(code+' · '+problem)
        charged=set()
        for finding in row['findings']:
            exact(finding,('rule','level','where','observation','repair'), code)
            rule,level=finding['rule'],finding['level']
            require(rule in RULES and level in COST,'未知扣分代码或程度 '+code)
            axis={'detail':RULES[rule][1],'frame':RULES[rule][0],'zoom':'quality'}[manifest['stage']]
            require(axis in scores,'扣分项与维度不符 '+code)
            detail(finding['where'],code+' 扣分位置',2)
            detail(finding['observation'],code+' 缺陷',6)
            detail(finding['repair'],code+' 修复方法',4)
            key=(rule,unicodedata.normalize('NFKC',finding['where']).strip().casefold())
            require(key not in charged,'同一处同一缺陷重复扣分 '+code)
            charged.add(key)
            scores[axis]=max(0,scores[axis]-COST[level])
            if level in ('critical','obvious'):
                errors.append(code+' · '+rule+' · '+finding['observation'])
            deductions.append(dict(finding,id=code,field=axis,cost=COST[level]/10,evidence=ev))
        # A lone view limits the score. A flaw must also decrease that score.
        result={k:max(0,cap-(100-n))/10 for k,n in scores.items()}
        decisions.append(dict(id=code, ratings=result, evidence=ev, where=row['where'],
                              observations=notes, problems=row['unresolved'], ceiling=cap/10))
    return dict(rows=decisions, deductions=deductions, errors=errors, comparisons=comps)

def summary(manifest, answer, result, floor):
    require(type(floor) in (int,float) and math.isfinite(floor) and 9<=floor<=10, '无效的验收门槛')
    low=min(min(row['ratings'].values()) for row in result['rows'])
    below=[row['id'] for row in result['rows'] if min(row['ratings'].values())<floor]
    total=None
    if manifest['stage']=='frame':
        total=sum(round(row['ratings'][row['id']]*10)*WEIGHTS[row['id']] for row in result['rows'])/1000
    ok=low>=floor and not result['errors'] and (total is None or total>=floor)
    return dict(stage=manifest['stage'],case=answer['case'],reviewer=answer['reviewer'],run=answer['run'],
                comparisons=answer['comparisons'],limits=answer['limits'],count=len(result['rows']),
                threshold=floor,minimum=low,below=below,errors=result['errors'],deductions=result['deductions'],
                passed=ok,weighted=total)

def judge_guide():
    """Reveal observable categories only, without numeric targets, costs or grades."""
    return dict(version=PROTOCOL,axes=AXES,rules=RULES,severity=SEVERITIES,
                local=LOCAL,full=list(WEIGHTS))
