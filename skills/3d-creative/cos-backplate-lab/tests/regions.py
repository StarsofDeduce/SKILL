"""Offline contract checks for the region review. Synthetic fixtures, no camera or art evaluation."""
import copy
from pathlib import Path
import struct
import sys
import tempfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import detail_gate as gate
from trial_support import Trial,issue


def fail(func):
    try:
        func()
    except (ValueError, RuntimeError, OSError):
        return
    raise AssertionError("This evidence was expected to fail")


def placeholder(w, h, i):
    def chunk(k, raw):
        return struct.pack('>I', len(raw)) + k + raw + struct.pack('>I', zlib.crc32(k + raw))
    hdr = struct.pack('>IIBBBBB', w, h, 16, 2, 0, 0, 0)
    scan = b'\0' + bytes([i, 1, 2, 3, 4, 5]) * w
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', hdr)
            + chunk(b'IDAT', zlib.compress(scan * h)) + chunk(b'IEND', b''))


def exercise(root):
    scene = root / 'test.blend'
    scene.write_bytes(b'BLENDER synthetic fixture only '+bytes(64))
    src = gate.hashfile(scene)
    w, h = 199, 107
    grid = gate.grid_for(w, h, 2)
    assert len(grid) == 16 and grid[-1]['core'][-2:] == [w, h]
    assert sum((q[2]-q[0])*(q[3]-q[1]) for q in (r['core'] for r in grid)) == w*h
    fail(lambda: gate.grid_for(w, h, -1))
    fail(lambda: gate.grid_for(w, h, h))
    fail(lambda: gate.safe(root, '../test.blend'))
    for i, row in enumerate(grid):
        l,t,r,b = row['rect']
        p = root / (row['id']+'.png')
        p.write_bytes(placeholder(r-l, b-t, i))
        row.update(file=p.name, sha256=gate.hashfile(p), size=[r-l,b-t],
                   hardware_rt=False, trace='cpu_trace', seconds=1, bytes=p.stat().st_size)
    subject = root / 'subjects.json'
    gate.write(subject, dict(schema='cos-inventory-1', source_sha256=src, size=[w,h], frame=7,
       objects=[dict(id='a', zones=['A1','D2'], extra_required=False),
                dict(id='b', zones=[], extra_required=True)]))
    cam = dict(camera='Test', world_matrix=[[1]], frame=7, size=[w,h], lens=35, focus=8)
    gate.write(root / 'tiles.json',dict(schema='tile-run-1', kind='grid4', status='ok',
        ok=True, engine='CYCLES', camera=cam, samples=1, padding=2, source_name=scene.name,
        source_sha256=src, inventory_sha256=gate.hashfile(subject), object_count=2,
        backend='CPU', name='fixture', rows=grid))
    blank = gate.prepare(root)
    sheet = root / 'review.json'
    gate.write(sheet, blank)
    assert not gate.verify(root, scene, 7)['passed']
    assert all(row[k] is None for row in blank['zones']+blank['items'] for k in gate.FIELDS)
    data = copy.deepcopy(blank)
    data.update(reviewer='unit test', inventory_note='fixture with one part',
                parts_reviewed=True, limits='test only')
    doc = root / 'sample.png'
    doc.write_bytes(placeholder(11,9,44))
    data['proof'] = dict(test=dict(file=doc.name,sha256=gate.hashfile(doc)))
    # The pass boundary is tested on generated constants, never on a production review.
    for row in data['zones']+data['items']:
        row.update(note='unit '+row['id'],placement=9,geometry=9,surface=9,wear=9,
                   wear_detail=dict(location='edge',cause='contact',intensity='light',protected='rear'))
    data['items'][0].update(inspection='camera')
    data['items'][1].update(inspection='supplement',proof=['test'])
    data['parts'] = [dict(data['items'][1],id='piece',parent='b')]

    def check(d):
        gate.write(sheet,d)
        return gate.verify(root, scene, 7)
    for section in ('items','parts','zones'):
        for key in gate.FIELDS:
            bad = copy.deepcopy(data)
            bad[section][0][key] = 8.999
            assert not check(bad)['passed']
        bad = copy.deepcopy(data)
        bad[section][0]['wear_detail']['protected'] = ' EDGE '
        assert not check(bad)['passed']
    for section in ('items','zones'):
        bad = copy.deepcopy(data)
        bad[section].pop()
        fail(lambda:check(bad))
    bad = copy.deepcopy(data)
    bad['items'][0]['zones'].pop()
    assert not check(bad)['passed']
    bad = copy.deepcopy(data)
    bad['parts'][0]['proof'] = []
    assert not check(bad)['passed']
    bad = copy.deepcopy(data)
    bad['parts'][0]['parent'] = 'unknown'
    fail(lambda:check(bad))
    bad = copy.deepcopy(data)
    bad['minimum'] = 8
    fail(lambda:check(bad))
    bad = copy.deepcopy(data)
    bad['proof']['duplicate'] = bad['proof']['test']
    fail(lambda:check(bad))
    bad = copy.deepcopy(data)
    bad['items'][0]['issues'] = ['open']
    assert not check(bad)['passed']
    assert not check(dict(data,parts_reviewed=False))['passed']
    result = check(data)
    assert not result['passed'] and not result['blind']['verified']
    fail(lambda:gate.admit(root,scene,7))
    with Trial() as trial:
        receipt,_,_=issue(trial,sheet,'detail')
        assert receipt['passed'] and receipt['count']==19
        signed_checks(root,scene,subject,doc,sheet)

def signed_checks(root,scene,subject,doc,sheet):
    result=gate.verify(root,scene,7)
    assert result['passed'] and result['passed_count'] == dict(zones=16,items=3)
    fail(lambda:gate.admit(root,scene,7))
    gate.page(root,result)
    assert gate.admit(root,scene,7)==result
    fail(lambda:gate.admit(root,scene,8))
    stored=sheet.read_bytes()
    signed=gate.load(sheet)
    for section in ('items','parts','zones'):
        for field in gate.FIELDS:
            forged=copy.deepcopy(signed)
            forged[section][0][field]=10
            gate.write(sheet,forged)
            assert not gate.verify(root,scene,7)['passed']
            sheet.write_bytes(stored)
    for p in (scene,subject,doc,root/'B2.png',root/'detail.html',sheet):
        old=p.read_bytes()
        p.write_bytes(old+b' ')
        fail(lambda:gate.admit(root,scene,7))
        p.write_bytes(old)
    assert gate.admit(root,scene,7)==result

if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='region-test-') as stage:
        exercise(Path(stage))
    print('REGIONS_OK 16, all four dimensions, placement evidence, parts, scene, frame, review and page integrity')
