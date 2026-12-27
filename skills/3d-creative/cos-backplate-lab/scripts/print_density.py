"""300 PPI for print-ready PNG and PSD files. No resampling or colour conversion.

Write only to new files. The public filename receives validated bytes.
"""
from contextlib import contextmanager
import io
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import zlib

PPI = 300
PPM = round(PPI / 0.0254)
PNG = b'\x89PNG\r\n\x1a\n'
RESOLUTION_INFO = struct.pack('>IHHIHH', PPI << 16, 1, 1, PPI << 16, 1, 1)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(stream, n):
    data = stream.read(n)
    require(len(data) == n, '文件被截断')
    return data


def chunk(tag, value):
    body = tag + value
    return struct.pack('>I', len(value)) + body + struct.pack('>I', zlib.crc32(body))


PHYS = chunk(b'pHYs', struct.pack('>IIB', PPM, PPM, 1))


def _exif(data):
    """Change only IFD0 resolution fields. Retain all other tags and offsets."""
    buf = bytearray(data)
    tiff = memoryview(buf)[6 if data.startswith(b'Exif\0\0') else 0:]
    order = {b'MM': '>', b'II': '<'}.get(bytes(tiff[:2]))
    require(order and len(tiff) >= 8, '无法解析 EXIF 字节序')
    magic, start = struct.unpack_from(order+'HI', tiff, 2)
    require(magic == 42 and 8 <= start <= len(tiff)-2, '无法解析 EXIF IFD0')
    count, = struct.unpack_from(order+'H', tiff, start)
    end = start+2+12*count+4
    require(end <= len(tiff), 'EXIF 目录被截断')
    tags = set()
    for offset in range(start+2, end-4, 12):
        key, kind, n, ptr = struct.unpack_from(order+'HHII', tiff, offset)
        if key not in (282, 283, 296):
            continue
        require(key not in tags, 'EXIF 密度标签重复')
        tags.add(key)
        if key == 296:
            require(kind == 3 and n == 1, 'EXIF 密度单位无效')
            struct.pack_into(order+'H', tiff, offset+8, 2)  # inches
        else:
            require(kind == 5 and n == 1 and 8 <= ptr <= len(tiff)-8 and
                    (ptr+8 <= start or ptr >= end), 'EXIF 分辨率偏移无效')
            a, b = struct.unpack_from(order+'II', tiff, ptr)
            if not b or a != PPI*b:
                struct.pack_into(order+'II', tiff, ptr, PPI, 1)
    return bytes(buf)


def _png(f, total, deep):
    require(read(f, 8) == PNG, 'PNG 文件头异常')
    changes, seen = [], set()
    pixels = 0
    while True:
        start = f.tell()
        length, tag = struct.unpack('>I4s', read(f, 8))
        require(length <= 0x7fffffff and start+12+length <= total, 'PNG 块长度异常')
        if not seen:
            require(tag == b'IHDR' and length == 13, '缺少 PNG 画幅')
        if tag in (b'IHDR', b'pHYs', b'eXIf'):
            require(tag not in seen and length <= 16*1024*1024, '重复或过长的 PNG 元数据')
            value = read(f, length)
            crc = zlib.crc32(value, zlib.crc32(tag))
            if tag == b'IHDR':
                w, h, bits = struct.unpack_from('>IIB', value)
                require(w and h, 'PNG 画幅为空')
            elif tag == b'pHYs':
                require(not pixels and length == 9, 'PNG 密度块异常')
                x, y, unit = struct.unpack('>IIB', value)
                require(unit in (0, 1) and (unit or x == y), '请先确认非方形像素的像素比例')
                if (x, y, unit) != (PPM, PPM, 1):
                    changes.append((start, 21, PHYS))
            else:
                after = _exif(value)
                if after != value:
                    changes.append((start, length+12, chunk(tag, after)))
        else:
            if tag == b'IDAT':
                if b'IDAT' not in seen and b'pHYs' not in seen:
                    changes.append((start, 0, PHYS))
                pixels += length
            if deep or tag == b'IEND':
                crc, left = zlib.crc32(tag), length
                while left:
                    block = read(f, min(1 << 20, left))
                    crc = zlib.crc32(block, crc)
                    left -= len(block)
            else:
                f.seek(length, 1)
                crc = None
        stored, = struct.unpack('>I', read(f, 4))
        require(crc is None or crc == stored, 'PNG CRC 校验失败 '+repr(tag))
        seen.add(tag)
        if tag == b'IEND':
            require(not length and pixels and f.tell() == total, 'PNG 数据流不完整')
            return w, h, bits, changes


def _psd(f, total):
    raw = read(f, 26)
    require(raw[:6] == b'8BPS\x00\x01', '需要普通 PSD 文件')
    h, w, bits = struct.unpack_from('>IIH', raw, 14)
    require(w and h, 'PSD 画布为空')
    size_pos = 30+int.from_bytes(read(f, 4), 'big')
    f.seek(size_pos)
    length = int.from_bytes(read(f, 4), 'big')
    end = f.tell()+length
    require(end+6 <= total, 'PSD 图像资源区被截断')
    seen, changes = False, []
    while f.tell() < end:
        sig, rid, name_len = struct.unpack('>4sHB', read(f, 7))
        require(sig == b'8BIM', 'PSD 资源签名异常')
        f.seek(name_len+int(name_len % 2 == 0), 1)
        n = int.from_bytes(read(f, 4), 'big')
        off = f.tell()
        require(off+n+n%2 <= end, 'PSD 资源越界')
        if rid == 1005:
            require(not seen and n == 16, 'PSD 分辨率资源重复或无效')
            seen = True
            data = read(f, 16)
            target = bytearray(data)
            for pos in (0, 8):
                struct.pack_into('>IH', target, pos, PPI << 16, 1)
            if target != data:
                changes.append((off, 16, bytes(target)))
        else:
            f.seek(n+n%2, 1)
    if not seen:
        resource = struct.pack('>4sHHI', b'8BIM', 1005, 0, 16) + RESOLUTION_INFO
        changes.append((size_pos, 4, struct.pack('>I', length+len(resource)) + resource))
    return w, h, bits, changes

def _scan(path, *, deep=False):
    path = Path(path)
    read_meta = {'.png': _png, '.psd': _psd}.get(path.suffix.lower())
    require(read_meta, '正式输出请使用 PNG 或 PSD，EXR 母版和网页预览保留原状')
    with path.open('rb') as f:
        total = os.fstat(f.fileno()).st_size
        w, h, bits, edits = read_meta(f, total, deep) if read_meta is _png else read_meta(f, total)
    return dict(ppi=PPI, size=[w, h], bits=bits,
                print_cm=[round(px*2.54/PPI, 2) for px in (w, h)]), edits


def check(path, *, deep=False):
    """Only read the actual file. Never trust a sidecar or a file name."""
    data, edits = _scan(path, deep=deep)
    require(not edits, Path(path).name+' 缺少 300 PPI，或横纵密度、EXIF 与交付要求不符。请先用 print_density.py export 另存。')
    return data


def _stream_copy(f, dst, edits):
    for start, old, replacement in edits:
        require(start >= f.tell(), '元数据区重叠')
        while f.tell() < start:
            dst.write(read(f, min(start-f.tell(), 1 << 20)))
        f.seek(old, 1)
        dst.write(replacement)
    shutil.copyfileobj(f, dst, length=1 << 20)


def _copy(src, dst, edits):
    with src.open('rb') as f:
        _stream_copy(f, dst, edits)


def _version(p):
    stat = p.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


@contextmanager
def new_output(destination):
    """Publish a new, verified file. No destination is exposed before 300 PPI passes."""
    target = Path(destination)
    require(not os.path.lexists(target), '请指定不存在的输出名')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.ppi-') as tmp:
        pending = Path(tmp)/target.name
        yield pending
        require(not pending.is_symlink() and pending.is_file(), '未生成普通输出文件')
        check(pending, deep=True)
        # The temporary file and target share a volume. Hard-link creation is
        # atomic and exclusive. A filesystem without links gets checked bytes.
        try:
            os.link(pending, target)
        except FileExistsError:
            raise
        except OSError:
            with pending.open('rb') as source, target.open('xb') as dest:
                try:
                    shutil.copyfileobj(source, dest, 1 << 20)
                except BaseException:
                    dest.close()
                    target.unlink(missing_ok=True)
                    raise


def export(source, target):
    """Write a separate print copy. Never edit an existing delivery in place."""
    src, dst = Path(source), Path(target)
    require(src.suffix.lower() == dst.suffix.lower(), '源和输出扩展名必须一致')
    require(src.is_file(), '需要普通本地文件')
    before = _version(src)
    data, edits = _scan(src, deep=True)
    with new_output(dst) as pending:
        with pending.open('xb') as f:
            _copy(src, f, edits)
        require(data == check(pending), '图像尺寸或位深变化')
        require(before == _version(src), '写入期间源文件已变化')
    return data


def encoded_png(stream, raw, colour=b''):
    """Set the density on an encoded in-memory PNG, before writing its first byte."""
    packed = io.BytesIO()
    packed.write(raw[:33])
    packed.write(colour)
    packed.write(raw[33:])
    end = packed.tell()
    packed.seek(0)
    _, _, _, edits = _png(packed, end, True)
    packed.seek(0)
    _stream_copy(packed, stream, edits)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='mode', required=True)
    c = sub.add_parser('check', help='Read-only validation, including PNG CRCs')
    c.add_argument('files', type=Path, nargs='+')
    e = sub.add_parser('export', help='Write a separate copy with 300 PPI metadata')
    e.add_argument('input', type=Path)
    e.add_argument('output', type=Path)
    args = p.parse_args()
    if args.mode == 'export':
        export(args.input, args.output)
        args.files = [args.output]
    for f in args.files:
        print(json.dumps(dict(file=f.name, **check(f, deep=True)), ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, struct.error) as err:
        raise SystemExit('300 PPI · '+str(err))
