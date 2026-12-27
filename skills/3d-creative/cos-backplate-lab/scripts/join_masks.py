"""Replace only Cryptomatte in a multilayer render, using the same camera and a separate geometry coverage pass.
A fresh file is produced. Input files are never modified by this module.
"""
import sys, json, os, hashlib, argparse, gc, math
from pathlib import Path
import OpenEXR as exr
import numpy as np

def digest(p):
    with p.open('rb')as fh:return hashlib.file_digest(fh,'sha256').hexdigest()
def hashes(x):
    def array_hash(channel):
        return hashlib.sha256(memoryview(channel.pixels).cast('B')).hexdigest()
    return {k:array_hash(v) for p in x.parts for k,v in p.channels.items()}

def merge(src,geometry,out,report):
    if not __debug__:raise RuntimeError('Use Python without -O. The channel comparisons must be enabled.')
    if out.suffix.lower()!='.exr' or report.suffix.lower()!='.json' or out.resolve()==report.resolve():raise ValueError('Specify new EXR and JSON output paths.')
    if out.exists() or report.exists():raise FileExistsError("Use an unused output file and log")
    image=exr.File(str(src),separate_channels=True)
    geo=exr.File(str(geometry),separate_channels=True)
    hdr=image.header()
    manifest=geo.header()
    for k in ('Frame','Camera','dataWindow','displayWindow'):
        assert str(hdr[k])==str(manifest[k]),(k,hdr[k],manifest[k])
    labels=[p.name()for p in image.parts]
    assert 'Composite.Combined'in labels
    live={p.name():p for p in image.parts}
    donor={p.name():p for p in geo.parts}
    crypto=[k for k in live if '.Crypto'in k]
    assert set(crypto)==set(k for k in donor if '.Crypto'in k) and len(crypto)>=4
    h={k:v for k,v in hdr.items()if k.startswith('cryptomatte/')}
    g={k:v for k,v in manifest.items()if k.startswith('cryptomatte/')}
    assert set(h)==set(g)
    for k in h:
        if k.endswith('/manifest'):
            a=json.loads(h[k]);b=json.loads(g[k])
            common=a.keys()&b.keys()
            assert len(common)>=1 and len(common)>=.7*min(len(a),len(b))
            assert all(a[n]==b[n] for n in common)
        else:assert h[k]==g[k]
    # No renaming, delta transforms, denoising or filtering of the ID channels.
    before=hashes(image)
    assert all(c.pixels.dtype==np.float32 for p in image.parts for c in p.channels.values())
    assert all(p.header['compression']==exr.ZIP_COMPRESSION for p in image.parts)
    assert not any('.CryptoAsset' in k for k in crypto), 'Check asset passes separately.'
    expected={key:val for key,val in before.items()if '.Crypto'not in key}
    expected.update({key:val for key,val in hashes(geo).items()if '.Crypto'in key})
    check={}
    for kind in ['Object','Material']:
        keys=[k for k in crypto if '.Crypto'+kind in k]
        def c(p,k,ch):return p[k].channels[k+'.'+ch].pixels
        def weight(p):
            z=np.zeros_like(c(p,keys[0],'g'))
            for k in keys:
                z+=c(p,k,'g');z+=c(p,k,'a')
            return z
        initial=weight(live);correct=weight(donor)
        assert np.isfinite(correct).all()
        assert correct.min()>=-.00001 and correct.max()<1.00005,('Invalid geometric coverage',kind,float(correct.min()),float(correct.max()))
        assert np.count_nonzero(correct>0.)>correct.size*.10
        check[kind]=dict(initial_max=float(initial.max()),initial_over_1_001=int(np.count_nonzero(initial>1.001)),
                         revised_min=float(correct.min()),revised_max=float(correct.max()),revised_over_1_001=int(np.count_nonzero(correct>1.001)))
        del initial,correct
    for k in crypto:
        a,b=live[k],donor[k]
        assert set(a.channels.keys())==set(b.channels.keys())
        for chan in a.channels:
            dst=a.channels[chan].pixels
            orig=b.channels[chan].pixels
            assert dst.dtype==orig.dtype==np.float32 and dst.shape==orig.shape
            np.copyto(dst,orig)
    for k,v in g.items():hdr[k]=v
    hdr['SelectionSource']='Independent camera coverage pass. Volume objects excluded. Surface IDs retain alpha cutouts. No color or Z change.'
    hdr['SelectionSamples']=str(manifest.get('cycles.ViewLayer.samples',''))
    details=dict(paths=[src.name,geometry.name],frame=hdr.get('Frame'),beauty_samples=hdr.get('cycles.ViewLayer.samples'),geometry_samples=hdr['SelectionSamples'],weights=check,channels=len(expected),unchanged_noncrypto=sorted(k for k in before if '.Crypto'not in k),source_sha256=digest(src))
    print('coverage checked',check,flush=True)
    image.write(str(out))
    assert out.stat().st_size>0
    del image,geo,donor,live,dst,orig,b,a
    gc.collect()
    back=exr.File(str(out),separate_channels=True)
    assert [p.name()for p in back.parts]==labels
    assert hashes(back)==expected
    assert all(back.header()[k]==v for k,v in g.items())
    assert back.header().get('SelectionSource') and back.header()['BlenderMultiChannel']==hdr['BlenderMultiChannel']
    assert all(p.header['compression']==exr.ZIP_COMPRESSION for p in back.parts)
    details['verified_all_channel_bytes']=True
    details['exr_hashes_by_plane']=expected
    details['output_sha256']=digest(out)
    with report.open('x',encoding='utf8')as log:json.dump(details,log,ensure_ascii=False,indent=2)
    print('EXR OK',out.name,len(labels),len(expected),flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ['image','mask_render','output','report']:parser.add_argument(k,type=Path)
    args=parser.parse_args();merge(args.image,args.mask_render,args.output,args.report)
