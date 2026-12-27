"""Python 3.10+ standard library only. File and ZIP directory index. Never extracts archives."""
import argparse,os,time,zipfile,json,sqlite3,struct,re,hashlib
from pathlib import Path
import datetime as dt
EXTS=set('blend fbx glb gltf obj ply stl abc usd usdc usda usdz uasset umap vdb hdr exr jpeg jpg png tga tif tiff webp zip 7z rar pbra ztl sbsar tx psd abr hgt hgt.gz dem geotiff jp2'.split())
PART=('downloading','crdownload','part','partial','tmp','aria2','download','bc!')
GEOS={'blend','fbx','glb','gltf','obj','ztl','abc','usd','usdz','stl','ply','uasset'}
def stamp():return dt.datetime.now().astimezone().isoformat(timespec='seconds')
def zipinfo(file):
 with zipfile.ZipFile(file) as z:
  items=[i for i in z.infolist() if not i.is_dir()]
  if len(items)>100000:return 'large-zip',0,'','','',''
  geo=[]; v1=set(); v2=[]; v0=hashlib.sha256()
  for i in items:
   name=i.filename.rsplit('/',1)[-1];ext=name.rsplit('.',1)[-1].lower()
   v0.update((i.filename+'\0'+str(i.file_size)+' '+str(i.CRC)+'\n').encode('utf8',errors='replace'))
   if ext in GEOS:geo.append(name)
   if ext in EXTS:
    v2.append(name)
    v1.update(x.lower() for x in re.findall(r'(?i)(?:^|[_. -])(albedo|basecolor|diffuse|normal|nor_gl|nor_dx|roughness|rough|gloss|displacement|height|metallic|metalness|cavity|emission|opacity|arm|ao|[1248]k|16k|32k)(?=[_. -]|$)',name))
  return ('encrypted' if any(i.flag_bits&1 for i in items) else 'zip-index'),len(items),' | '.join(geo[:24]),' '.join(sorted(v1)),' '.join(v2[:3000])[:50000],v0.hexdigest()
def files(path,errors):
 if not path.is_dir():errors.append(str(path)+' unavailable');return
 for root,dirs,fs in os.walk(path,onerror=lambda ex:errors.append(str(ex))):
  dirs[:]=[n for n in dirs if not os.path.islink(os.path.join(root,n)) and not getattr(os.path,'isjunction',lambda x:False)(os.path.join(root,n))]
  for n in fs:
   ext='hgt.gz'if n.lower().endswith('.hgt.gz')else n.rsplit('.',1)[-1].lower()
   if ext not in EXTS and ext not in PART:continue
   f=Path(root,n)
   try:
    if f.is_symlink():continue
    s=f.stat()
    yield f,ext,s.st_size,s.st_mtime_ns
   except OSError as e:errors.append(str(e))
def build(db,paths,settle):
 if any(not root.is_dir() for root in paths):
  raise FileNotFoundError('Source folder unavailable. Retained previous index. To scan available roots only, supply --roots and a separate --db.')
 db.parent.mkdir(exist_ok=True,parents=True)
 v2=[]; rows=[];v4=stamp()
 con=sqlite3.connect(db)
 if con.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0] and con.execute('PRAGMA application_id').fetchone()[0]!=20261222:raise ValueError('Not a COS asset index')
 con.execute('PRAGMA application_id=20261222')
 con.execute('CREATE TABLE IF NOT EXISTS inventory (file TEXT PRIMARY KEY, ext TEXT, bytes INTEGER, mtime INTEGER, status TEXT, members INTEGER, models TEXT, tokens TEXT, names TEXT, directory_id TEXT)')
 con.execute('CREATE TABLE IF NOT EXISTS history (stamp TEXT, snapshot TEXT)')
 v6={r[0]:r for r in con.execute("SELECT * FROM inventory WHERE ext='zip' AND status='zip-index'")}
 for v5 in paths:
  for f,ext,size,v1 in files(v5,v2):
   item=[str(f),ext,size,v1]
   v0=('listed',0,'','','','')
   if ext in PART or size<=0 or time.time()-v1/1e9<settle or Path(str(f)+'.aria2').exists():v0=('pending',0,'','','','')
   elif ext=='zip':
    prev=v6.get(str(f))
    if prev and list(prev[:4])==item:v0=prev[4:]
    else:
     try:
      v0=zipinfo(f)
      st=f.stat()
      if st.st_size!=size or st.st_mtime_ns!=v1:v0=('pending',0,'','','','')
     except Exception as ex:v0=('unreadable',0,'','','','');v2.append(str(f)+' '+str(ex)[:150])
   elif ext in {'rar','7z'}:v0=('archive-name',0,'','','','')
   rows.append((*item,*v0))
 if not rows:raise RuntimeError('No files. Preserved previous index.')
 with con:
  con.execute('DELETE FROM inventory')
  con.executemany('INSERT OR REPLACE INTO inventory VALUES (?,?,?,?,?,?,?,?,?,?)',rows)
  v3={'started':v4,'finished':stamp(),'roots':[str(p) for p in paths],'settle_seconds':settle,'total':len(rows),'counts':dict(con.execute('SELECT status,COUNT(*) FROM inventory GROUP BY status')),'zip_directory_duplicates':con.execute("SELECT COUNT(*) FROM (SELECT directory_id FROM inventory WHERE directory_id<>'' GROUP BY directory_id HAVING COUNT(*)>1)").fetchone()[0],'issues':v2[:80]}
  con.execute('INSERT INTO history VALUES (?,?)',(stamp(),json.dumps(v3,ensure_ascii=False)))
 con.close()
 print(json.dumps(v3,ensure_ascii=False,indent=2))
def search(db,query,limit):
 con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
 terms=query.lower().split()
 v0=0
 for s in con.execute("SELECT file,models,tokens,status,names FROM inventory WHERE status NOT IN ('pending','unreadable','encrypted') ORDER BY file COLLATE NOCASE"):
  text=' '.join(s).lower()
  if all(t in text for t in terms):
   print(s[0],s[3],s[1][:120],s[2]);v0+=1
   if v0>=limit:break
 con.close()
 if not v0:print('No matching indexed paths. Expand keywords and check unindexed archives.')
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('--db',type=Path,required=True,help='A private SQLite index outside the skill folder.')
 ap.add_argument('--roots',nargs='+',type=Path,help='Asset directories to index. Required to build.')
 ap.add_argument('--settle',type=int,default=120)
 ap.add_argument('--find');ap.add_argument('--limit',type=int,default=16)
 a=ap.parse_args()
 if a.find is not None:
  if not a.find.strip() or a.limit<1:ap.error('Choose a search term and positive result limit.')
  if a.roots:ap.error('Use --roots when building, or --find when reading.')
  if not a.db.is_file():ap.error('Build the index first with --db and --roots.')
  search(a.db,a.find,a.limit)
 else:
  if not a.roots:ap.error('Set --roots explicitly. No default directories will be scanned.')
  build(a.db,[p.expanduser().resolve() for p in a.roots],max(0,a.settle))
