"""Require 16 independently rendered camera regions and explicit per-subject review.
Checks image evidence, grid geometry and independently signed observations.
No image metric auto-awards a score. Requires Python 3.11+ and system OpenSSH for signature verification.
"""
from pathlib import Path, PureWindowsPath
import argparse,hashlib,json,math,re,sys,struct
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_dual
import blind

GRID=tuple(r+str(c) for r in 'ABCD' for c in range(1,5))
FIELDS=('placement','geometry','surface','wear')
SCHEMA='cos-detail-review-2'
THRESHOLD=9.0

def require(cond,why):
    if not cond: raise ValueError(why)

def hashfile(p):
    with p.open('rb')as f: return hashlib.file_digest(f,'sha256').hexdigest()

def load(p):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj:raise ValueError('Repeated key '+str(k))
            obj[k]=v
        return obj
    return json.loads(p.read_text('utf-8-sig'),object_pairs_hook=unique)

def write(path,obj):
    require(not path.is_symlink(),'Report is a symlink')
    content=json.dumps(obj,ensure_ascii=False,indent=1,allow_nan=False)+'\n'
    stage=path.with_name(path.name+'.tmp')
    with stage.open('x',encoding='utf-8',newline='\n')as f:f.write(content)
    stage.replace(path)

def safe(root,rel):
    require(isinstance(rel,str) and bool(rel) and not PureWindowsPath(rel).drive and
            not rel.startswith(('/', '\\')) and ':' not in rel and '\\' not in rel and
            '..' not in Path(rel).parts,'Use paths inside the review folder')
    p=(root/rel).resolve()
    require(p.is_relative_to(root) and p.is_file() and p.stat().st_size>0,'Missing evidence '+rel)
    return p

def grid_for(w,h,pad):
    require(type(w)is int and type(h)is int and w>=4 and h>=4 and type(pad)is int and 0<=pad<=min(w,h)//4,
            'Invalid camera dimensions or border margin')
    rows=[]
    for j in range(4):
        for i in range(4):
            l,t,r,b=i*w//4,j*h//4,(i+1)*w//4,(j+1)*h//4
            rows.append(dict(id=GRID[j*4+i],core=[l,t,r,b],
                  rect=[max(0,l-pad),max(0,t-pad),min(w,r+pad),min(h,b+pad)]))
    return rows

def verify_assembly(subjects,scene,archive=False):
    """Reports are part of the hashed inventory. A file cannot be silently removed."""
    report=subjects.get("assembly")
    if report is not None:
        require(isinstance(report,dict) and report.get("schema")=="cos-assembly-result-1"
                and report.get("scene_sha256")==subjects.get("source_sha256")
                and report.get("frame")==subjects.get("frame")
                and report.get("within_limits") is True
                and isinstance(report.get("checks"),list) and report["checks"]
                and all(isinstance(x,dict) and x.get("issues")==[] and x.get("measured")
                        for x in report["checks"]), "Assembly check missing or failed")
    if scene is not None and not archive:
        path=Path(str(scene)+".fit.json")
        require(not path.is_symlink() and (not path.exists() or path.is_file()),
                "Invalid assembly sidecar")
        require((report is None and not path.exists()) or
                (report is not None and path.is_file() and hashfile(path)==report.get("plan_sha256")),
                "Assembly plan changed. Recheck the saved scene and repeat the regions.")


def read_capture(folder,scene=None,frame=None,archive=False):
    root=folder.resolve()
    tr=safe(root,'tiles.json')
    capture=load(tr)
    require(isinstance(capture,dict),'Missing capture data')
    require(capture.get('schema')=='tile-run-1' and capture.get('kind')=='grid4'
            and capture.get('status')=='ok' and capture.get('ok') is True
            and not capture.get('through_glass') and capture.get('engine')=='CYCLES',
            'Need a completed camera border session')
    cam=capture['camera']
    w,h=cam['size']
    require(cam.get('camera') and cam.get('world_matrix') and type(cam.get('frame')) is int
            and capture.get('samples',0)>0,'Missing camera, frame or sampling evidence')
    if frame is not None: require(frame==cam['frame'],'Frame changed')
    require(re.fullmatch('[a-f0-9]{64}',capture['source_sha256']),'Source fingerprint missing')
    if scene is not None:
        require(hashfile(scene)==capture['source_sha256'],'The saved scene has changed. Re-render the regions.')
    expected=grid_for(w,h,capture['padding'])
    files=set()
    require(len(capture['rows'])==16,'Need 16 local exposures')
    for exp,r in zip(expected,capture['rows']):
        key=exp['id']
        require(all(exp[k]==r[k]for k in ('id','core','rect')),'Wrong or stale border '+key)
        left,top,right,bottom=r['rect']
        p=safe(root,r['file'])
        require(p not in files and p.suffix.lower()=='.png' and p.stem==key,'Repeated or mislabeled image '+key)
        files.add(p)
        meta=verify_dual.png(p)
        require(meta['size']==[right-left,bottom-top]==r['size'] and meta['bits']==16 and
                hashfile(p)==r['sha256'] and p.stat().st_size==r['bytes'],'Image changed or resized '+key)
        hw=r['hardware_rt']
        require((type(hw)is bool or hw is None) and hw is capture['rows'][0]['hardware_rt'] and capture['backend'] in ('CPU','HIP','OPTIX','CUDA','ONEAPI','METAL')
                and (not hw or capture['backend']not in ('CPU','CUDA')) and (capture['backend']!='OPTIX' or hw is True)
                and r['trace']==('hardware_trace' if hw else 'cpu_trace' if capture['backend']=='CPU' else 'gpu_trace')
                and type(r.get('seconds')) in (float,int) and math.isfinite(r['seconds']) and r['seconds']>=0,'Missing actual device evidence '+key)
    ip=safe(root,'subjects.json')
    subjects=load(ip)
    require(subjects['schema']=='cos-inventory-1' and subjects['source_sha256']==capture['source_sha256']
            and subjects['size']==cam['size'] and subjects['frame']==cam['frame'],'Inventory changed or belongs to another scene')
    if not archive or 'inventory_sha256' in capture:
        require(hashfile(ip)==capture.get('inventory_sha256'),'Inventory hash mismatch')
    codes=[row['id']for row in subjects['objects']]
    require(codes and all(isinstance(k,str) and k.strip()for k in codes) and len(set(codes))==len(codes),'Empty inventory or duplicate objects')
    if not archive or 'object_count' in capture:
        require(len(codes)==capture.get('object_count'),'Inventory count changed')
    verify_assembly(subjects,scene,archive)
    return capture,subjects

def prepare(folder):
    folder=folder.resolve()
    c,inventory=read_capture(folder)
    def card(key):
        return dict(id=key,placement=None,geometry=None,surface=None,wear=None,note='',issues=[],
                    wear_detail=dict(location='',cause='',intensity='',protected=''))
    items=[]
    for item in inventory['objects']:
        it=card(item['id'])
        it.update(zones=item.get('zones',[]),inspection='',proof=[])
        items.append(it)
    return dict(schema=SCHEMA,capture_sha256=hashfile(folder/'tiles.json'),
       inventory_sha256=hashfile(folder/'subjects.json'),minimum=9,reviewer='',limits='',
       zones=[card(k) for k in GRID],items=items,parts=[],proof={},
       inventory_note='',parts_reviewed=False)

def merged_items(j,expected):
    originals=set(expected)
    parts=j.get('parts',[])
    require(isinstance(parts,list),'Parts must be a list')
    for row in parts:
        key=row['id'];parent=row['parent']
        require(isinstance(key,str)and key.strip()and key not in expected and parent in originals,
                'Part needs a unique name and a host object')
        expected[key]=dict(id=key,name=key,source='合并部件',type='part',group=expected[parent].get('group'),
                           zones=[],extra_required=True,blockers=[])
    return j['items']+parts


def scorecard(row,limit):
    errors=[]
    for k in FIELDS:
        n=row.get(k)
        if type(n)not in (int,float) or not math.isfinite(n) or not limit<=n<=10:
            errors.append(k)
    if not isinstance(row.get('note'),str) or row['note'].strip().lower() in ('','-','none','n/a','待定','无','待查','未填'):errors.append('note')
    wear=row.get('wear_detail')
    if not isinstance(wear,dict):
        errors.append('wear_detail')
    else:
        for field in ('location','cause','protected'):
            value=wear.get(field)
            if not isinstance(value,str) or not value.strip() or value.strip().lower() in ('-','none','n/a','待定','无','待查','未填'):
                errors.append('wear_detail.'+field)
        if wear.get('intensity') not in ('light','moderate','heavy'):
            errors.append('wear_detail.intensity')
        if str(wear.get('location')).strip().casefold()==str(wear.get('protected')).strip().casefold():errors.append('same wear and protected area')
    if row.get('issues')!=[]:errors.append('open issues')
    return errors

def verify(folder,scene=None,frame=None,*,archive=False):
    folder=folder.resolve()
    capture,inv=read_capture(folder,scene,frame,archive=archive)
    records=safe(folder,'review.json')
    j=load(records)
    require(j.get('schema')==SCHEMA and j['capture_sha256']==hashfile(folder/'tiles.json') and
            j['inventory_sha256']==hashfile(folder/'subjects.json'),'Review belongs to another run')
    expected={q['id']:q for q in inv['objects']}
    joined=merged_items(j,expected)
    conditions=j.get('minimum')
    require(type(conditions)in (int,float) and THRESHOLD<=conditions<=10,'The per-item floor is at least 9')
    errors=[]
    auth=blind.inspect(j,folder,'detail')
    if not auth['passed']:
        errors.append(auth['reason'])
        errors.extend(auth.get('errors',[]))
    conditions=max(conditions,auth.get('threshold',9))
    if not isinstance(j.get('limits'),str) or not j['limits'].strip():
        errors.append('Specify the inspection limits or scope')
    if j.get('parts_reviewed') is not True or not isinstance(j.get('inventory_note'),str) or not j['inventory_note'].strip():
        errors.append('Review merged assets and describe coverage')
    if not isinstance(j.get('reviewer'),str) or not j['reviewer'].strip():errors.append('Review author is missing')
    for section,keys in [('zones',set(GRID)),('items',set(expected))]:
        names=[q['id']for q in (j['zones'] if section=='zones' else joined)]
        require(len(names)==len(keys)and set(names)==keys,'Missing or repeated '+section)
    docs=j.get('proof',{})
    used={r['sha256'] for r in capture['rows']}
    for code,proof in docs.items():
        require(isinstance(code,str) and bool(code.strip()),'Expected a proof identifier')
        require(proof['sha256'] not in used,'Use the original proof key instead of repeating an image')
        used.add(proof['sha256'])
        p=safe(folder,proof['file'])
        require(p.name not in {v+'.png' for v in GRID} and p.suffix.lower() in ('.png','.exr','.jpg','.webp','.jpeg','.json','.csv') and
                p.name not in ('check.json','review.json','tiles.json','subjects.json') and
                hashfile(p)==proof['sha256'],'Invalid supplementary evidence '+code)
    lows={}
    grades={}
    for label,rows in (('zones',j['zones']),('items',joined)):
        valid=[]
        for row in rows:
            key=row['id']
            missing=scorecard(row,conditions)
            if label=='items':
                source=expected[key]
                zones=row.get('zones',[])
                proof=row.get('proof',[])
                if not (isinstance(zones,list) and len(set(zones))==len(zones) and set(zones)<=set(GRID)
                        and set(source.get('zones',[]))<=set(zones)):missing.append('linked regions')
                if not (isinstance(proof,list) and set(proof)<=set(docs)):missing.append('proof')
                if row.get('inspection') not in ('camera','supplement','both'):missing.append('inspection')
                if not zones and not proof:missing.append('no evidence')
                if (not source.get('zones') or source.get('extra_required') or row.get('inspection')in ('supplement','both')) and not proof:
                    missing.append('extra evidence required')
                if row.get('inspection')in ('camera','both') and not zones:missing.append('camera proof')
                if source.get('blockers'):missing.append('geometry or dependency alert')
            if missing:errors.append(label+' '+key+' · '+', '.join(missing))
            else:valid.append(min(row[k]for k in FIELDS))
        lows[label]=min(valid,default=None)
        grades[label]=len(valid)
    if not auth['verified']:
        grades=dict(zones=0,items=0)
        lows=dict(zones=None,items=None)
    return dict(schema='cos-gate-1',blind=auth,passed=not errors,threshold=conditions,passed_count=grades,
                minimum_passed=lows,objects=len(expected),errors=errors,scene_sha256=capture['source_sha256'],
                dimensions=list(FIELDS),wear_required=True,
                capture_sha256=j['capture_sha256'],inventory_sha256=j['inventory_sha256'],
                review_sha256=hashfile(records),camera=capture['camera'],backend=capture['backend'])

def resolve(folder):
    root=Path(folder).resolve()
    if (root/'tiles.json').is_file():return root
    g=load(safe(root,'gpu.json'))
    require(g.get('status')=='ok' and g.get('task')=='tiles','Choose a completed local exposure folder')
    p=safe(root,g['selected']['output'])
    require(p.name=='tiles.json' and hashfile(p)==g['selected']['sha256'],'Capture report does not match its session')
    return p.parent


def page(folder,result,before=None):
    import detail_ui
    root=folder.resolve()
    target=root/'detail.html'
    old=root/'check.json'
    if old.exists():require(load(old).get('schema')=='cos-gate-1','Report path is already in use')
    prefix=b'<!-- cos-detail-page-1 -->\n'
    if target.exists():
        require(not target.is_symlink() and target.is_file() and target.read_bytes().startswith(prefix),
                'Do not overwrite unrelated HTML')
    data=prefix+detail_ui.make(root,result,previous=before)
    stage=root/'detail.html.tmp'
    with stage.open('xb')as f:f.write(data)
    stage.replace(target)
    record=dict(result,html_sha256=hashlib.sha256(data).hexdigest())
    write(old,record)
    return target


def admit(folder,scene,frame=None):
    result=verify(folder,scene,frame)
    require(result['blind']['verified'] and result['blind']['passed'],'BLIND_PENDING '+result['blind']['reason'])
    require(result['passed'],'Detail review pending or below threshold: '+str(result['errors'][:3]))
    prior=load(safe(folder.resolve(),'check.json'))
    require(prior.pop('html_sha256',None)==hashfile(safe(folder.resolve(),'detail.html')),
            'Review page missing or changed. Run check again')
    require(result==prior,'Run check for this exact review before final render')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['init','check'])
    p.add_argument('folder',type=Path)
    p.add_argument('--scene',type=Path,required=True)
    p.add_argument('--frame',type=int)
    p.add_argument('--before',type=Path,help='Optional earlier capture with exactly the same camera')
    a=p.parse_args()
    root=resolve(a.folder)
    require(not root.is_relative_to(Path(__file__).resolve().parents[1]),'Keep projects outside the skill')
    if a.action=='init':
        require(not (root/'review.json').exists(),'Existing reviews are never overwritten')
        sheet=prepare(root)
        require(hashfile(a.scene)==load(root/'tiles.json')['source_sha256'],'Scene changed')
        write(root/'review.json',sheet)
    result=verify(root,a.scene,a.frame)
    html=page(root,result,resolve(a.before) if a.before else None)
    print('DETAIL_PAGE',html)
    print('DETAIL_OK' if result['passed'] else 'DETAIL_PENDING',result['passed_count'],result['minimum_passed'])
    if a.action=='check':
        for e in result['errors'][:12]:print(e)
        return 0 if result['passed'] else 2
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,TypeError,KeyError,RuntimeError,OSError,IndexError,AttributeError,struct.error,OverflowError)as exc:
        print('DETAIL_ERROR',exc,file=sys.stderr)
        raise SystemExit(1)
