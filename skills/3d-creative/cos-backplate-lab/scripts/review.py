"""Verify externally signed observations and calculate weighted grades from deductions."""
from pathlib import Path
import argparse,json,math,csv
import blind
import blind_rules
WEIGHTS=blind_rules.WEIGHTS
GATES=['brief_matched','no_people','all_assets_reviewed','physical_pass','repeatable','native_crop_reviewed','clean_plate','rights_checked']
VIEWS=['whole','hero','ground','background','before','after']
def check(record,root,role=None):
 issues=[]
 auth=blind.inspect(record,root,'frame',role)
 if not auth['passed']:
  issues.append(auth['reason'])
  issues.extend(auth.get('errors',[]))
 floor=max(9,auth.get('threshold',9))
 def evidence(ref,label):
  if not isinstance(ref,str) or not ref.strip():issues.append(label+' 缺路径');return
  p=(root/ref).resolve()
  if p.suffix.lower() not in ('.png','.exr','.jpg','.jpeg','.tif','.tiff','.webp') or not p.is_file() or p.stat().st_size<64:
   issues.append(label+' 证据不可用 '+ref);return
  return p
 if not str(record.get('camera_lock','')).strip():issues.append('缺机位、分辨率、曝光记录')
 if not str(record.get('iteration','')).strip():issues.append('缺改动与复核结论')
 for k in GATES:
  if record.get('gates',{}).get(k) is not True:issues.append('未过 '+k)
 seen=set()
 for k in VIEWS:
  p=evidence(record.get('views',{}).get(k),k)
  if p:
   if p in seen:issues.append('重复使用同一视图 '+k)
   seen.add(p)
 asset_file=root/record.get('assets_csv','assets.csv')
 rows=[]
 if asset_file.is_file():
  with asset_file.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 if not rows:issues.append('缺逐件台账')
 ids=set()
 for i,row in enumerate(rows,2):
  name=row.get('id','')
  if not name or name in ids:issues.append(f'台账第{i}行 ID 缺失或重复')
  ids.add(name)
  for k in ('source','scale','silhouette','construction','surface','age','support','variation','check'):
   if not (row.get(k) or '').strip():issues.append(name+' 缺 '+k)
  if row.get('check')!='pass':issues.append(name+' 待修')
  evidence(row.get('proof'),name)
 score=0
 for key,weight in WEIGHTS.items():
  row=record.get('scores',{}).get(key,{})
  n=row.get('rating')
  if type(n) not in (int,float) or not math.isfinite(n) or not 0<=n<=10:issues.append('缺有效评分 '+key);continue
  if n<floor:issues.append('单项低于'+str(float(floor))+' '+key)
  if not str(row.get('reason') or '').strip():issues.append('缺观察结论 '+key)
  if row.get('view') not in VIEWS:issues.append('缺图证 '+key)
  score+=n*weight
 if score<floor*100-1.e-7:issues.append('加权总分不达标')
 return dict(blind=auth,passed=not issues,weighted=round(score/100,4) if auth['verified'] else None,assets=len(rows),issues=issues,meaning='仅采信签发的独立审片。程序核对签名、证据和扣分，视觉观察由独立审片方负责。')

if __name__=='__main__':
    import sys
    if hasattr(sys.stdout,'reconfigure') and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding='utf-8')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import review_page

    ap=argparse.ArgumentParser(description='Check one rating sheet and refresh its project review page.')
    ap.add_argument('record',type=Path)
    opts=ap.add_mutually_exclusive_group()
    opts.add_argument('--delivery',type=Path,help='Use this project manifest if not in an ancestor folder')
    opts.add_argument('--sheet-only',action='store_true',help='Read the rating sheet only. Never certifies a project.')
    a=ap.parse_args()
    result=check(blind.read(a.record),a.record.parent)
    result['sheet_passed']=result['passed']
    if a.sheet_only:
        result['scope']='sheet-only'
        result['meaning']+=' 只读单表检查，不能作为项目交付结论。'
    else:
        result['scope']='delivery'
        try:
            page=review_page.refresh_for_sheet(a.record,a.delivery)
            result['page']=page
            if not page['passed']:
                result['issues'].append('审片页未通过，查看 page.issues')
        except review_page.ERRORS+(ImportError,) as exc:
            result['issues'].append('审片页未就绪 · '+str(exc))
        result['passed']=not result['issues'] and result.get('page',{}).get('passed',False)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result['passed'] else 2)
