"""Read a Cycles multilayer EXR. List IDs, or export 16-bit matte selections from a JSON recipe.
Uses OpenEXR 3.x, numpy and Pillow in a separate Python environment. No Blender state is changed.
"""
from pathlib import Path
import print_density
import argparse,json,sys,re
import numpy as np
import OpenEXR
from PIL import Image

def encoded_id(text):
    v=int(text,16)
    return v^(1<<23) if ((v>>23)&255) in (0,255) else v

def inspect(path):
    doc=OpenEXR.File(str(path), separate_channels=True, header_only=True)
    channels={c.name for part in doc.parts for c in part.header['channels']}
    v2={}
    for part in doc.parts:
        v0=part.header
        for k,v in v0.items():
            if not k.startswith('cryptomatte/') or not k.endswith('/manifest'):continue
            v1=k.rpartition('/')[0]
            if not v0.get(v1+'/name'):continue
            group=v0[v1+'/name']
            if v0.get(v1+'/conversion')!='uint32_to_float32':continue
            v3=sorted(c[:-2] for c in channels if re.fullmatch(re.escape(group)+r'\d{2}\.[rR]',c))
            v2[group]=dict(ranks=v3,ids=json.loads(v))
    return dict(file=path.name,parts=[p.name() for p in doc.parts],channels=sorted(channels),groups=v2)

def audit(values,info,names):
    result={}
    for title in names:
        group=info['groups'][title]
        ranks=group['ranks']
        if not ranks:raise ValueError('Missing layers in '+title)
        known=np.array(sorted({encoded_id(v)for v in group['ids'].values()}),dtype='uint32')
        if not len(known)or len(known)!=len(group['ids']):raise ValueError('Empty ID table or collision in '+title)
        def get(part,name):
            field=values[part+'.'+name] if part+'.'+name in values else values[part+'.'+name.upper()]
            if field.dtype!=np.float32:raise TypeError('32-bit float channels required.')
            return field
        pairs=[(get(k,x).view('uint32'),get(k,y))for k in ranks for x,y in [('r','g'),('b','a')]]
        total=np.zeros_like(pairs[0][1])
        bad_ids=0
        low=0.
        for labels,wt in pairs:
            if not np.isfinite(wt).all():raise ValueError('Non-finite coverage in '+title)
            low=min(float(wt.min()),low)
            total+=wt
            for i in range(0,len(wt),256):
                ids=labels[i:i+256][wt[i:i+256]>0.]
                idx=np.searchsorted(known,ids)
                bad_ids+=int(np.count_nonzero(known[np.minimum(idx,len(known)-1)]!=ids))
        n_high=int(np.count_nonzero(total>1.001))
        if not np.isfinite(total).all():raise ValueError('Non-finite sum in '+title)
        result[title]=dict(depth=len(pairs),minimum_weight=low,peak_sum=float(total.max()),over_1_001=n_high,
                         unknown_codes=bad_ids,ok=(not bad_ids and low>=-1e-5 and n_high==0))
        del total
    return result
def require_coverage(check):
    bad={k:v for k,v in check.items()if not v['ok']}
    if bad:raise ValueError('Inspect Cryptomatte weighting before extracting masks. Use an independent surface pass as needed. '+str(bad))
def check_file(path,info,report):
    if report.exists():raise FileExistsError(report)
    doc=OpenEXR.File(str(path),separate_channels=True)
    v2={k:v.pixels for part in doc.parts for k,v in part.channels.items()}
    v0=audit(v2,info,list(info['groups']))
    with report.open('x',encoding='utf8')as v1:json.dump(v0,v1,ensure_ascii=False,indent=2)
    print(v0,flush=True)
    require_coverage(v0)
def export(path,info,recipe,dest):
    plan=json.loads(recipe.read_text(encoding='utf-8-sig'))
    if not plan:raise ValueError('Empty recipe.')
    jobs=[]
    for title,item in plan.items():
        if re.search(r'[<>:"/\\|?*\x00-\x1f]',title) or not title.strip(' .'):
            raise ValueError('Use a plain output name: '+title)
        target=dest/(title+'.png')
        if target.exists():raise FileExistsError(target)
        group=info['groups'][item['group']]
        if not group['ranks']:raise ValueError('No matching channels: '+item['group'])
        pattern=re.compile(item['pattern'])
        matches={n:v for n,v in group['ids'].items() if pattern.search(n)}
        if not matches:raise ValueError(title+' matched no manifest IDs.')
        codes=np.array(sorted({encoded_id(v) for v in matches.values()}),np.uint32)
        jobs.append((target,group['ranks'],codes,matches))
    doc=OpenEXR.File(str(path), separate_channels=True)
    values={k:v.pixels for part in doc.parts for k,v in part.channels.items()}
    def channel(k):
        x=values[k] if k in values else values[k[:-1]+k[-1].upper()]
        if x.dtype!=np.float32:raise ValueError('32-bit EXR required for ID matching: '+k)
        return x
    require_coverage(audit(values,info,sorted({item['group'] for item in plan.values()})))
    outputs=[]
    for target,ranks,codes,matches in jobs:
        mask=np.zeros(channel(ranks[0]+'.g').shape,np.float32)
        for layer in ranks:
            for label,coverage in [('r','g'),('b','a')]:
                uid=channel(layer+'.'+label).view(np.uint32)
                alpha=channel(layer+'.'+coverage)
                if not np.isfinite(alpha).all():raise ValueError('Non-finite coverage in '+layer)
                for i in range(0,len(uid),384):
                    m=uid[i:i+384];idx=np.searchsorted(codes,m)
                    keep=(m==codes[np.minimum(idx,len(codes)-1)])
                    mask[i:i+384]+=alpha[i:i+384]*keep
        value=np.rint(np.clip(mask,0.,1.)*65535).astype(np.uint16)
        if not np.any(value):raise ValueError(target.name+' is empty. Check visibility, occlusion and depth ranks.')
        outputs.append((target,value,len(matches)))
    dest.mkdir(parents=True,exist_ok=True)
    for target,value,count in outputs:
        with print_density.new_output(target) as pending:
            with pending.open('xb') as fp:
                Image.fromarray(value).save(fp,'PNG',dpi=(print_density.PPI,)*2)
        with Image.open(target) as check:
            if not np.array_equal(np.asarray(check),value):raise IOError(target)
        print(target.name,count,'manifest IDs,',int(np.count_nonzero(value)),'nonzero pixels')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('path',type=Path)
    ap.add_argument('--list',dest='listing',type=Path)
    ap.add_argument('--check',type=Path,help='Validate weights and all actual ID codes, write a new JSON report.')
    ap.add_argument('--recipe',type=Path)
    ap.add_argument('--dest',type=Path)
    a=ap.parse_args()
    info=inspect(a.path)
    print({k:len(v['ids']) for k,v in info['groups'].items()})
    if a.listing:
        with a.listing.open('x',encoding='utf8') as out:json.dump(info,out,ensure_ascii=False,indent=2)
    if not info['groups']:sys.exit('No usable Cryptomatte manifests found.')
    if a.check:check_file(a.path,info,a.check)
    if a.recipe:
        if not a.dest:ap.error('--recipe requires --dest')
        export(a.path,info,a.recipe,a.dest)
