"""CPU-only package check. Uses synthetic data in a temporary folder and no external services."""
from pathlib import Path
import ast
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def invoke(tool, *args, expected=0):
    cmd = [sys.executable, '-B', '-X', 'utf8', str(ROOT/'scripts'/f'{tool}.py')]
    cmd += [str(a) for a in args]
    job = subprocess.run(cmd, text=True, encoding='utf8', capture_output=True, check=False)
    require(job.returncode == expected, f"{tool} returned {job.returncode}\n{job.stderr}\n{job.stdout[:400]}")
    return job.stdout


def check_files():
    files = list((ROOT/'scripts').glob('*.py'))
    for path in files:
        ast.parse(path.read_bytes(), filename=path.name)
    templates = list((ROOT/'templates').glob('*.json'))
    for path in templates:
        json.loads(path.read_text(encoding='utf-8-sig'))
    require(files and templates and (ROOT/'SKILL.md').is_file(), 'Incomplete skill tree')
    print(f'OK  {len(files)} Python files and {len(templates)} JSON templates')


def check_lens(temp):
    one = json.loads(invoke('shot_plan', ROOT/'templates/one-photo.json'))
    require(abs(one['brackets'][0]['lens_mm']-35.) < 1e-5, 'Calibration drift')
    require(max(one['rms_px']) < 1e-6, 'Projection drift')
    brief = json.loads(invoke('shot_plan', ROOT/'templates/brief.json'))
    require([q['lens_mm'] for q in brief['brackets']] == [25,35,50], 'Lens bracket drift')
    require(brief['texture_tests'][0]['try_side'] == 16384, 'Texel calculation drift')
    output = temp/'focus.json'
    invoke('focus_scale', output, '--width-px', 3000, '--gate-mm', 36, '--focal-mm', 35,
           '--f-number', 4, '--focus-m', 5, '--depths-m', 2, 5, 20)
    values = json.loads(output.read_text('utf8'))['positions']
    sizes = [v['disk_diameter_px'] for v in values]
    require(sizes[0] > sizes[1] == 0 and sizes[2] > 0, 'Focus plane drift')
    print('OK  35 mm calibration, bracket, texel density and depth of field')


def check_index(temp):
    folder = temp/'asset set'
    folder.mkdir()
    with zipfile.ZipFile(folder/'庭院.zip','w')as z:
        z.writestr('demo/WoodWindow.fbx', b'sample only')
        z.writestr('demo/Window_4K_Roughness.png', b'sample only')
    (folder/'pending.part').write_bytes(b'x')
    db = temp/'db'/'inventory.sqlite'
    invoke('asset_index', '--db', db, expected=2)
    require(not db.exists(), 'Unexpected implicit scan')
    data = json.loads(invoke('asset_index','--db',db,'--roots',folder,'--settle',0))
    require(data['counts']=={'zip-index':1,'pending':1}, 'Unexpected scan')
    hit = invoke('asset_index','--db',db,'--find','woodwindow fbx')
    require('庭院.zip' in hit and 'roughness' in hit.lower(), 'Search failed')
    require(not (folder/'demo').exists(), 'The sample must stay inside its ZIP')
    invoke('asset_index','--db',db,'--roots',folder/'missing',expected=1)
    require(hit==invoke('asset_index','--db',db,'--find','woodwindow fbx'), 'Missing root replaced the index')
    print('OK  explicit roots, ZIP search, pending item and unavailable source')


def check_review():
    data = json.loads(invoke('review',ROOT/'templates/review.json',expected=2))
    require(data['passed'] is False and data['issues'], 'A blank review must fail')
    print('OK  an empty evidence record cannot pass review')


if __name__ == '__main__':
    if sys.version_info < (3,11):
        raise SystemExit('Run the package check with Python 3.11 or newer.')
    check_files()
    with tempfile.TemporaryDirectory(prefix='cos-lab-test-') as folder:
        check_lens(Path(folder))
        check_index(Path(folder))
    check_review()
