"""Local fixtures for print metadata, including misleading sidecars and EXIF."""
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
from unittest import TestCase, main
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import print_density as density
import render_mrq_job as mrq
from review_page import Page, ROOT, read_json
from verify_dual import png

def fixture(tags=b'', tone=46):
    header = struct.pack('>IIBBBBB', 19, 11, 16, 2, 0, 0, 0)
    scan = b'\x00' + bytes([tone, 1, 2, 3, 4, 5])*19
    return (density.PNG + density.chunk(b'IHDR',header) + density.chunk(b'gAMA',struct.pack('>I',45455))
            + tags + density.chunk(b'IDAT',zlib.compress(scan*11)) + density.chunk(b'IEND',b''))

def phys(x,y):
    return density.chunk(b'pHYs',struct.pack('>IIB',x,y,1))

def exif(endian, value):
    pack = lambda fmt, *args: struct.pack(endian+fmt,*args)
    data = (b'II' if endian=='<' else b'MM')+pack('HI',42,24)+pack('IIIIH',value,1,value,1,3)
    for key,offset in [(282,8),(283,16)]:
        data += pack('HHII',key,5,1,offset)
    data += pack('HHIHHI',296,3,1,2,0,0)
    return density.chunk(b'eXIf',data)

def psd(extra):
    # Resource parser fixture, with an unrelated resource and an empty layer section.
    profile = b'8BIM'+struct.pack('>HHI',1039,0,4)+b'demo'
    pre = b'8BPS'+struct.pack('>H6xHIIHHI',1,3,11,19,16,3,0)
    return pre+struct.pack('>I',len(extra+profile))+extra+profile+bytes(6+19*11*6)

class TestDensity(TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.base=Path(d.name).resolve()

    def test_metadata_only(self):
        for i,old in enumerate([b'',phys(2834,2834),phys(11811,2834),phys(2834,11811)]):
            src=self.base/('原始 %d.png'%i)
            new=self.base/('新图 %d.png'%i)
            bits=fixture(old)
            src.write_bytes(bits)
            with self.assertRaises(ValueError):density.check(src)
            info=density.export(src,new)
            self.assertEqual(info,dict(ppi=300,bits=16,size=[19,11],print_cm=[0.16,0.09]))
            self.assertEqual(new.read_bytes(),fixture(phys(11811,11811)))
            self.assertEqual(src.read_bytes(),bits)
            self.assertEqual(png(src),png(new))
            with self.assertRaises(ValueError):density.export(src,new)
            with self.assertRaises(ValueError):density.export(src,src)
            original=new.read_bytes()
            second=self.base/('again %d.png'%i)
            density.export(new,second)
            self.assertEqual(original,second.read_bytes())

    def test_first_visible_bytes(self):
        dst=self.base/'delivery.png'
        with self.assertRaises(ValueError):
            with density.new_output(dst) as pending:
                pending.write_bytes(fixture(phys(2834,2834)))
                self.assertFalse(dst.exists())
        self.assertFalse(dst.exists())
        with density.new_output(dst) as pending:
            with pending.open('xb') as stream:
                density.encoded_png(stream,fixture())
            self.assertFalse(dst.exists())
        self.assertEqual(dst.read_bytes(),fixture(phys(11811,11811)))
        with self.assertRaises(ValueError):
            with density.new_output(dst):
                self.fail('Would clobber a delivery')
        self.assertEqual(list(self.base.iterdir()),[dst])

    def test_exif_and_physical_disagreement(self):
        for order in '<>':
            src=self.base/'EXIF.png'
            src.write_bytes(fixture(density.PHYS+exif(order,72)))
            with self.assertRaises(ValueError):density.check(src)
            dest=self.base/('LE.png' if order=='<' else 'BE.png')
            density.export(src,dest)
            self.assertEqual(dest.read_bytes(),fixture(density.PHYS+exif(order,300)))

    def test_bad_headers(self):
        for chunk in [density.PHYS*2,density.chunk(b'eXIf',b'bad'),density.chunk(b'pHYs',b'bad')]:
            x=self.base/'wrong.png';x.write_bytes(fixture(chunk))
            with self.assertRaises(ValueError):density.export(x,self.base/'out.png')
            self.assertFalse((self.base/'out.png').exists())
            self.assertEqual(x.read_bytes(),fixture(chunk))
        x.write_bytes(fixture(density.PHYS)[:-7])
        with self.assertRaises(ValueError):density.check(x)
        damaged=bytearray(fixture(density.PHYS));damaged[-19]^=1;x.write_bytes(damaged)
        with self.assertRaises(ValueError):density.check(x,deep=True)

    def test_psd_and_units(self):
        def block(v):return b'8BIM'+struct.pack('>HHIIHHIHH',1005,0,16,v<<16,1,1,v<<16,1,1)
        for i,first in enumerate([b'',block(72)]):
            src=self.base/'original.psd';src.write_bytes(psd(first))
            dest=self.base/(str(i)+'.psd')
            with self.assertRaises(ValueError):density.check(src)
            density.export(src,dest)
            self.assertEqual(dest.read_bytes(),psd(block(300)))
            self.assertEqual(src.read_bytes(),psd(first))
            self.assertEqual(density.check(dest)['ppi'],300)

    def test_ue_completion_hook(self):
        # Emulate the callback only. No running editor or actual queue is implied.
        from unittest.mock import patch
        spool=self.base/'.mrq';spool.mkdir()
        plate=spool/'shot.png';plate.write_bytes(fixture(phys(2834,2834)))
        master=spool/'shot.exr';master.write_bytes(bytes(range(160)))
        fake=SimpleNamespace(log=lambda s:None,EditorPythonScripting=SimpleNamespace(set_keep_python_script_alive=lambda b:None))
        with patch.multiple(mrq,folder=self.base,ue=fake,proof={},errors=[],create=True):
            mrq.done(None,True)
        data=read_json(self.base/'ue_device.json')
        self.assertTrue(data['passed'])
        self.assertEqual(data['png_print']['shot.png']['ppi'],300)
        self.assertEqual(density.check(self.base/'shot.png')['ppi'],300)
        self.assertEqual((self.base/'shot.exr').read_bytes(),bytes(range(160)))

    def test_review_reads_files(self):
        d=read_json(ROOT/'templates/delivery.json')
        d['files'].update(final='A.png',clean='B.png',before='old.png')
        d['print']={'final':{'ppi':300},'clean':{'ppi':300}}
        (self.base/'A.png').write_bytes(fixture(phys(2834,2834)))
        (self.base/'B.png').write_bytes(fixture(density.PHYS,76))
        (self.base/'old.png').write_bytes(fixture(phys(2834,2834),80))
        p=Page(d,self.base,self.base/'x.html')
        p.media()
        self.assertNotIn('final',p.data['print'])
        self.assertEqual(p.data['print']['clean']['ppi'],300)
        self.assertTrue(any('成片 300 PPI' in msg for msg in p.issues))
        density.export(self.base/'A.png',self.base/'A300.png')
        d['files']['final']='A300.png'
        p=Page(d,self.base,self.base/'x.html');p.media()
        self.assertEqual(set(p.data['print']),{'final','clean'})
        self.assertFalse(any('300 PPI' in msg for msg in p.issues))

if __name__=='__main__':
    main(verbosity=2)
