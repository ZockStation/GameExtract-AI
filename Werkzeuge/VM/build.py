from pathlib import Path
import tarfile,gzip
import json,hashlib
lock=json.loads(Path('alpine.json').read_text())
def get(n):
 p=Path(n)
 expected=lock[n]
 if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError(n)
 return p
get('kernel')
files={}
def unpack(p,prefix=''):
 for t in (tarfile.open(p),):
    for m in t:
        n=prefix+m.name.removeprefix('./')
        if not n or n.startswith('.') or '/..' in n or n.startswith('/'):continue
        if m.isfile() or m.islnk():files[n]=(0o100000|m.mode&0o777,t.extractfile(m).read())
        elif m.issym():files[n]=(0o120777,m.linkname.encode())
for name in lock:
 if name.endswith('.apk'):
    unpack(get(name))
unpack(Path('powershell-7.7.1-linux-musl-x64.tar.gz'),'ps/')
files['ps/pwsh']=(0o100755,files['ps/pwsh'][1])
files['bin/sh']=(0o120777,b'busybox')
files['init']=(0o100755,b'''#!/bin/sh
/bin/busybox --install -s /bin
export PATH=/bin:/usr/bin:/ps
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
export HOME=/work TMPDIR=/work DOTNET_CLI_HOME=/work DOTNET_EnableDiagnostics=0 POWERSHELL_TELEMETRY_OPTOUT=1 DOTNET_PROCESSOR_COUNT=2
echo GXBOOT
python3 -B /runner.py
poweroff -f
''')
files['etc/passwd']=(0o100644,b'root:x:0:0:root:/root:/bin/sh\nworker:x:1000:1000::/work:/bin/sh\n')
files['etc/group']=(0o100644,b'root:x:0:\nworker:x:1000:\n')
def pack(out,entries):
 i=0
 def add(n,m,b):
    nonlocal i
    i+=1;n=n.encode()+b'\0'
    head=b'070701'+(''.join('%08x'%x for x in (i,m,0,0,1,1,len(b),0,0,0,0,len(n),0))).encode()+n
    out.write(head+b'\0'*(-len(head)%4)+b+b'\0'*(-len(b)%4))
 dirs=set(['dev','proc','sys','tmp','work','etc','input'])
 for n in entries:
    while '/' in n:
        n=n.rsplit('/',1)[0];dirs.add(n)
 for n in sorted(dirs):add(n,0o40755,b'')
 for n,(m,b) in entries.items():add(n,m,b)
 add('TRAILER!!!',0,b'')
 out.write(b'\0'*(-out.tell()%512))
with gzip.open('root.gz','wb',compresslevel=2) as f:pack(f,files)
