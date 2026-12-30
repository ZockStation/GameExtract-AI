"""Local installation. Python 3.12 x64, Windows. No pip or admin rights."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import html
import zipfile

SOURCE = Path(__file__).resolve().parent
T = SOURCE / 'templates'
VM = Path('Werkzeuge/VM')


def digest(path, expected):
    algorithm = {64: 'sha256', 128: 'sha512'}[len(expected)]
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest() == expected


def verify(target, expected):
    if not target.is_file() or not digest(target, expected):
        raise ValueError(f'Missing or invalid local package: {target}')


def inputs(plan, vm):
    for target, sha, url in plan:
        yield target, sha, url, url.rsplit('/',1)[1]
    if vm:
        base = 'https://dl-cdn.alpinelinux.org/alpine/v3.22/'
        for name, sha in json.loads((SOURCE/VM/'alpine.json').read_text()).items():
            path = 'releases/x86_64/netboot/vmlinuz-virt' if name == 'kernel' else 'main/x86_64/'+name
            yield VM/name, sha, base+path, path.rsplit('/',1)[1]


def preflight(root, items, dry):
    cache = root/'Downloads'
    missing = []
    prepared = []
    for target, sha, url, name in items:
        if not url.startswith('https://') or Path(name).name != name:
            raise ValueError('Unsafe package reference')
        archive = name.endswith(('.zip','.whl'))
        dst = root/target
        if archive and dst.is_file() and dst.stat().st_size:
            print('Reuse installed',dst)
            continue
        src = cache/name
        if not archive and dst.is_file():
            src = dst
        if not src.is_file():
            print('Required',name,url)
            missing.append((name,url,sha))
        else:
            print('Local',src)
            prepared.append((src,dst,sha,archive))
    if dry:
        return False
    if missing:
        cache.mkdir(exist_ok=True)
        page = cache/'sources.html'
        rows = ['<!doctype html><meta charset="utf-8"><title>GameExtract AI</title>',
                '<h1>Manual downloads / Manuelle Downloads</h1>',
                '<p>Review docs/Third-party.md first. Save these files here under the exact names shown.</p>',
                '<p>Zuerst docs/Third-party.md lesen. Dateien mit den angezeigten Namen hier speichern.</p>']
        for name,url,sha in missing:
            rows.append(f'<p><a rel="noreferrer" href="{html.escape(url)}">{html.escape(name)}</a> '
                        f'<code>{html.escape(sha)}</code></p>')
        page.write_text(chr(10).join(rows),'utf8')
        print('Manual downloads required. Open',page,'and rerun setup.')
        return False
    for src,_,sha,_ in prepared:
        verify(src,sha)
    for src,dst,_,archive in prepared:
        if archive:
            unpack(src,dst)
        elif src != dst:
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dst)
    return True


def unpack(package, target):
    with zipfile.ZipFile(package) as archive:
        for entry in sorted(archive.infolist(),key=lambda z: Path(z.filename).name == target.name):
            name = Path(entry.filename).name
            if package.suffix == '.whl':
                if not name.startswith('ffmpeg-win-x86_64-') or not name.endswith('.exe'):
                    continue
                name = 'ffmpeg.exe'
            if not name.lower().endswith(('.exe', '.dll')) or ':' in name:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            out = target.with_name(name)
            temp = out.with_name(out.name + '.part')
            with archive.open(entry) as inp, temp.open('wb') as stream:
                shutil.copyfileobj(inp, stream)
            temp.replace(out)
    if not target.is_file():
        raise FileNotFoundError(target)


def packages(profile, vm):
    for line in (T/'downloads.txt').read_text().splitlines():
        group, path, sha, url = line.split()
        if group in ('core', 'model', profile) or (vm and group == 'vm'):
            yield Path(path), sha, url
    for line in (T/'sha256.txt').read_text().splitlines():
        sha, name = line.split()
        yield Path('Modelle')/name, sha, ('https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/'
            'resolve/e1bd2361e113c6445bcacb4f1f9c8b99e46a2dda/UD-Q4_K_XL/' + name)


def configure(root, profile):
    for folder in ('Cache','Protokolle','Ergebnisse','Projekte','Konfiguration','Downloads'):
        (root/folder).mkdir(exist_ok=True)
    config = root/'Konfiguration'
    key = config/'lokal.key'
    if not key.exists():
        key.write_text(secrets.token_hex(32), 'ascii')
    cfg = json.loads((T/'opencode.json').read_text('utf8'))
    cfg['providers']['lokal']['settings']['apiKey'] = key.read_text().strip()
    cfg['mcp']['servers']['gx']['command'] = [sys.executable,'-X','utf8','-I','-B',str(root/'Werkzeuge/gx.py')]
    asr = json.loads((T/'asr.json').read_text('utf8'))
    asr['models'][0]['path'] = str(root/'Modelle/parakeet-tdt-0.6b-v3-q8_0.gguf')
    for file, data in [('opencode.json',cfg), ('asr.json',asr)]:
        (config/file).write_text(json.dumps(data, ensure_ascii=False, indent=2),'utf8')
    shutil.copyfile(T/'umgebung.json',config/'umgebung.json')
    flags = (T/'backend.txt').read_text()
    if profile == 'cpu':
        flags = flags.replace('-ngl all -ncmoe 14','-ngl 0').replace('-fa on','-fa auto')
    (config/'backend.txt').write_text(flags,'utf8')
    (config/'profile.txt').write_text(profile,'ascii')
    (config/'python.txt').write_text(sys.executable,'utf8')


def build_vm(root, offline):
    vm = root/VM
    dl = root/'Downloads'
    runtime = vm/'Runtime'
    if not (runtime/'qemu-system-x86_64.exe').exists() or not (runtime/'share/bios-256k.bin').exists():
        subprocess.run([dl/'7zr.exe','x',dl/'7z2607-x64.exe','-oZip','-y'],cwd=dl,check=True)
        subprocess.run([dl/'Zip/7z.exe','x',dl/'qemu-w64-setup-20261218.exe',
                        '-o'+str(runtime),'-y','qemu-system-x86_64.exe','*.dll',r'share\*.bin'],
                       cwd=dl,check=True)
        if not (runtime/'qemu-system-x86_64.exe').is_file():
            raise FileNotFoundError(runtime)
    if not (vm/'root.gz').exists() or not (vm/'kernel').exists():
        if offline:
            for name in json.loads((vm/'alpine.json').read_text()):
                if not (vm/name).is_file():
                    raise FileNotFoundError(name)
        subprocess.run([sys.executable,'-I','-B','build.py'],cwd=vm,check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--target',type=Path)
    parser.add_argument('--profile',choices=['cpu','cuda'])
    parser.add_argument('--offline',action='store_true',help='Compatibility option. Setup is always offline.')
    parser.add_argument('--no-vm',action='store_true')
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args()
    if sys.platform != 'win32' or sys.version_info[:2] != (3,12) or sys.maxsize < 2**32:
        parser.error('Install Python 3.12 x64 from python.org')
    root = args.target or (SOURCE if args.dry_run else Path(input('Install folder [Enter = here]: ').strip().strip('"') or SOURCE))
    root = root.resolve()
    profile = args.profile or ('cuda' if shutil.which('nvidia-smi') else 'cpu')
    if not args.profile and not args.dry_run:
        profile = input(f'Profile cpu / cuda [{profile}]: ').strip().lower() or profile
    if profile not in ('cuda','cpu') or str(root).startswith('\\\\') or root == Path(root.anchor):
        parser.error('Use a dedicated local directory and cpu or cuda')
    print(root, profile)
    if root != SOURCE and root.exists() and any(root.iterdir()) and not (root/'.gx-install').is_file():
        parser.error('Target must be empty or a previous standalone installation')
    vm_ready = all((root/VM/f).is_file() for f in ('kernel','root.gz','Runtime/qemu-system-x86_64.exe','Runtime/share/bios-256k.bin'))
    plan = list(packages(profile,not args.no_vm and not vm_ready))
    items = list(inputs(plan, not args.no_vm and not vm_ready))
    if args.dry_run:
        preflight(root, items, True)
        return
    if root != SOURCE:
        root.mkdir(parents=True, exist_ok=True)
        (root/'.gx-install').touch()
        for item in (SOURCE/'files.txt').read_text('utf8').splitlines()+['files.txt']:
            src = SOURCE/item
            dst = root/item
            if not src.resolve().is_relative_to(SOURCE) or not dst.resolve().is_relative_to(root):
                raise ValueError(item)
            dst.parent.mkdir(parents=True,exist_ok=True)
            if dst.exists() and item.startswith('Arbeitsaufträge/'):
                continue
            shutil.copyfile(src,dst)
    if not preflight(root, items, False):
        raise SystemExit(2)
    if not args.no_vm and not vm_ready:
        build_vm(root,True)
    configure(root,profile)
    print('Ready: GameExtract AI starten.bat')


if __name__ == '__main__':
    main()
