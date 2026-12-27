"""Package only the explicitly listed public files into two reproducible archives."""
import argparse
import ast
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
NAME = 'cos-backplate-lab'
VERSION = '1.2.1'
LIST = ROOT / 'tools' / 'release-files.txt'
REPO_ONLY = {'.gitignore', '.gitattributes', 'tools/bundle.py', 'tools/release-files.txt'}
DOC_ART = 'docs/capabilities-zh.png'


def approved_files():
    result = {}
    keys = set()
    for line in LIST.read_text(encoding='utf-8').splitlines():
        name = line.strip()
        if not name or name.startswith('#'):
            continue
        rel = PurePosixPath(name)
        if (rel.is_absolute() or '..' in rel.parts or ':' in name or '\\' in name or
                name != rel.as_posix() or name.casefold() in keys or '.git' in rel.parts):
            raise ValueError(f'Invalid or duplicated release path {name!r}')
        path = ROOT / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f'Missing file or external link {name!r}')
        keys.add(name.casefold())
        data = path.read_bytes()
        if name.startswith("assets/photo-bench/") and name.endswith(".jpg"):
            if not re.fullmatch(r"assets/photo-bench/PH[0-9]{2}[.]jpg",name):
                raise ValueError("Unexpected photographic reference")
        elif name != DOC_ART:
            text = data.decode('utf-8')
            if re.search(r'(?im)(?:(?<![\w\\])[A-Za-z]:[\\/]|file:[/]{2}|(?:^|\s)/(?:Users|home)/[^/\s]+/)', text):
                raise ValueError(f'Review local path in {name}')
        result[name] = data
    for essential in ('LICENSE', 'NOTICE.md', 'LICENSES/GPL-3.0-or-later.txt',
                      'LICENSES/blender-skills-MIT.txt', 'scripts/cloth_fit.py',
                      'tests/cloth_blender.py', 'tests/cloth_report.py',
                      'scripts/recast_mesh.py', 'scripts/recast_source_blender.py',
                      'SKILL.md', 'README.md', 'agents/openai.yaml', 'assets/review.html',
                      'assets/detail.html', 'scripts/blender_print.py', 'scripts/print_density.py',
                      'tools/check.py','scripts/blind.py','references/blind-review.md','assets/photo-bench/gallery.html', DOC_ART):
        if essential not in result:
            raise ValueError(f'Missing required entry {essential}')
    # Refuse a release missing the two referenced license texts or Blender file notices.
    for name, marker in (("LICENSE", "Copyright (c) 2026 COS Backplate Lab contributors"),
                         ("LICENSES/GPL-3.0-or-later.txt", "END OF TERMS AND CONDITIONS"),
                         ("LICENSES/blender-skills-MIT.txt", "Copyright (c) 2026 blender-skills contributors")):
        if marker not in result[name].decode("utf-8"):
            raise ValueError(f"Check license text in {name}")
    blender_modules = {"bpy", "bpy_extras", "mathutils", "bmesh"}
    for name, data in result.items():
        if not name.endswith(".py"):
            continue
        text = data.decode("utf-8")
        modules = set()
        for node in ast.walk(ast.parse(text, name)):
            if isinstance(node, ast.Import):
                modules.update(item.name.split(".")[0] for item in node.names)
            if isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
            if isinstance(node, ast.Name) and node.id == "bpy":
                modules.add("bpy")
        if modules & blender_modules and not any(
                line == "# SPDX-License-Identifier: GPL-3.0-or-later" for line in text.splitlines()[:5]):
            raise ValueError(f"Review Blender license tag in {name}")
    sys.path.insert(0, str(ROOT / "scripts"))
    import blind_rules
    certified = {"assets/photo-bench/"+r["file"] for r in blind_rules.catalog().values()}
    if certified != {k for k in result if k.endswith(".jpg")}:
        raise ValueError("Missing or unregistered photographs")
    return result


def install_files(data):
    files = {n: b for n, b in data.items()
             if n not in REPO_ONLY and not n.startswith(('.github/', 'docs/'))}
    # Keep the full offline instructions. Drop only the optional poster and its link.
    md = files['README.md'].decode('utf-8')
    md = '\n'.join(s for s in md.splitlines() if DOC_ART not in s and s != '<br clear="right">')
    files['README.md'] = (re.sub(r'\n{3,}', '\n\n', md).rstrip() + '\n').encode('utf-8')
    return files


def pack(path, files):
    with ZipFile(path, 'x') as bundle:
        for name, body in sorted(files.items()):
            item = ZipInfo(f'{NAME}/{name}', date_time=(2026, 12, 27, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            bundle.writestr(item, body, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as bundle:
        if (bundle.testzip() is not None or len(files) != len(bundle.namelist()) or
                any(bundle.read(f'{NAME}/{n}') != b for n,b in files.items())):
            raise ValueError('Archive verification failed')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New folder outside the repository')
    args = parser.parse_args()
    out = args.output.resolve()
    if out.is_relative_to(ROOT) or os.path.lexists(out):
        parser.error('Choose an unused directory outside the repository')
    payload = approved_files()
    out.mkdir(parents=True)
    sums = []
    for suffix, files in (('-github', payload), ('', install_files(payload))):
        dest = out / f'{NAME}-v{VERSION}{suffix}.zip'
        digest = pack(dest, files)
        sums.append(digest + '  ' + dest.name)
        print(dest.name, len(files), digest)
    (out / 'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
