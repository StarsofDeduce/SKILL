"""Check automatic pages and negative cases without touching an existing project."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

scripts = Path(__file__).resolve().parents[1]/'scripts'
def run(tool, *args, expect=0):
    cmd=[sys.executable,'-B','-X','utf8',str(scripts/(tool+'.py')),*map(str,args)]
    r=subprocess.run(cmd,capture_output=True,encoding='utf8')
    if r.returncode!=expect:
        raise RuntimeError((r.returncode,r.stderr,r.stdout[:250]))
    return r.stdout

def check(test,reason):
    if not test:
        raise RuntimeError(reason)

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    for n in ['山林 01','夜岸 #2']:
        project=root/n
        run('review_page','init',project)
        page=project/(n+'_审片.html')
        spec=project/'审片清单.json'
        status=project/(n+'_审片_核验.json')
        check(page.is_file() and not json.loads(status.read_text('utf8'))['passed'],'missing draft or false pass')
        run('review_page','check',spec,expect=2)
        run('review_page','init',project,expect=1)
        current=page.read_bytes()
        page.write_text('manually changed',encoding='utf8')
        run('review_page','build',spec,expect=1)
        check(page.read_text('utf8')=='manually changed','overwrite')
        page.write_bytes(current)
        s=json.loads(spec.read_text('utf8'))
        s['caption']='</script><img src=x onerror=alert(1)>'
        s['files']['final']='../outside.png'
        spec.write_text(json.dumps(s),encoding='utf8')
        check('CHECK_FAILED' in run('review_page','check',spec,expect=2),'stale data')
        run('review_page','build',spec,expect=2)
        check(s['caption'] not in page.read_text('utf8'),'HTML injection')
        check(any('超出交付' in i for i in json.loads(status.read_text('utf8'))['errors']),'path escape')
    legacy=root/'第三个项目'/'04_审片'
    legacy.mkdir(parents=True)
    src=legacy/'review.json'
    src.write_bytes((scripts.parent/'templates/review.json').read_bytes())
    only=json.loads(run('review',src,'--sheet-only',expect=2))
    check(not only['passed'] and not list(legacy.parent.glob('*.html')),'read-only')
    data=json.loads(run('review',src,expect=2))
    html=legacy.parent/'第三个项目_审片.html'
    check(Path(data['page']['html'])==html and html.is_file() and not data['passed'],'missing automatic page')
    print('OK  new projects, automatic legacy page, incomplete evidence, stale files and overwrite protection')
