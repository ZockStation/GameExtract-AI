from pathlib import Path
import os,subprocess as sp,threading,base64,tempfile,shutil,re,sys
V=Path(__file__).resolve().parent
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

def execute(script,lang,inputs):
    ext={'python':'py','powershell':'ps1'}[lang]
    if len(script.encode())>65536 or len(inputs)>24 or sum(p.stat().st_size for p in inputs)>256*1024**2:raise ValueError('Limit 64 KiB Skript, 24 Dateien, 256 MiB')
    files={'runner.py':(0o100444,(V/'runner.py').read_bytes()),'input/task.'+ext:(0o100444,script.encode())}
    for i,p in enumerate(inputs):files['input/'+str(i)]=(0o100444,p.read_bytes())
    with tempfile.TemporaryDirectory(dir=V) as tmp:
        img=Path(tmp)/'vm.img'
        shutil.copyfile(V/'root.gz',img)
        import io
        b=io.BytesIO();pack(b,files)
        with img.open('ab') as f:f.write(b'\0'*(-f.tell()%4));f.write(b.getvalue())
        cmd=[V/'Runtime/qemu-system-x86_64.exe','-L',V/'Runtime/share','-nodefaults','-no-user-config','-machine','pc,accel=tcg','-cpu','max','-m','1536','-smp','2','-nic','none','-display','none','-monitor','none','-serial','stdio','-no-reboot','-kernel',V/'kernel','-initrd',img,'-append','console=ttyS0 quiet panic=1 random.trust_cpu=on']
        proc=sp.Popen(cmd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,cwd=V/'Runtime',creationflags=sp.CREATE_NO_WINDOW)
        timer=threading.Timer(150,proc.kill);timer.start()
        try:
            raw=proc.stdout.read(6500000)
            if len(raw)>=6500000:raise ValueError('Ausgabelimit')
            proc.wait()
        finally:
            timer.cancel()
            if proc.poll() is None:proc.kill();proc.wait()
        m=re.search(rb'GXRESULT (-?\d+)\r?\n(.*?)GXEND',raw,re.S)
        if not m:raise ValueError('VM abgebrochen '+repr(raw[-900:]))
        result=base64.b64decode(m[2])
        if int(m[1]):raise ValueError(result[:1200].decode(errors='replace'))
        return result
