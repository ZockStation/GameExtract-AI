"""Offline release checks. No external binaries, models or games required."""
from pathlib import Path
import tempfile, sys, os, json, shutil, subprocess, hashlib, zipfile

src = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src))
import install


def run(root, *args):
    subprocess.run([sys.executable,'-X','utf8','-I','-B',*args],cwd=root,check=True,timeout=60)


def workflow(root):
    sys.path[:0]=[str(root/'Agent'),str(root/'Werkzeuge')]
    import start, context_manager as cm, flow, gxstore
    assert cm.context_error('compaction.failed')
    assert cm.context_error('Compaction summary reached the output token limit')
    assert not cm.context_error('OK')
    p=root/'Arbeitsaufträge/probe.md'
    p.write_bytes('Ä\r\n\nB  '.encode())
    assert start.read_task_file('probe.md')=='Ä\r\n\nB  '
    j=root/'Ergebnisse/synthetic'
    j.mkdir()
    game=root/'Fixture'
    shutil.copytree(root/'Projekte/Pruefdaten',game)
    start.project(j,game)
    os.chdir(src)
    import gx
    db=gx.db
    flow.init(db)
    flow.put(db,'enabled',1)
    flow.phase(db,3)
    for i in range(4):
        f=j/f'{i}.wav'
        shutil.copyfile(gx.G/'probe.wav',f)
        db.execute('insert into tasks(src,pair,asset,wav,digest,asr) values(?,?,?,?,?,?)',
                   ('fixture',str(i),f.name,'out/'+f.name,gx.sha(f),'synthetic'))
    for i,label in enumerate('EUNU'):
        db.close()
        db=gx.db=gxstore.connect(gx.state/'stand.sqlite')
        before=flow.mark(db)
        batch=gx.listen(1)['batch']
        assert batch==i+1 and gx.listen(1)['batch']==batch
        gx.decide(batch,label,['synthetic'])
        assert flow.rotate(db,str(i),before)==0
    assert flow.level(db)==4
    for _ in range(4):
        gx.stage()
    assert flow.level(db)==8 and flow.status(db)['exportiert']==3
    assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
    assert [flow.rotate(db,'idle',flow.mark(db)) for _ in range(3)]==[1,2,3]
    db.close()
    print('4 persistent batches, QC, export, report and stall counter OK')


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'Test Installation ä'
    root.mkdir()
    for folder in ('Agent','tests','Werkzeuge','templates'):
        for f in (src/folder).glob('*'):
            if f.suffix not in ('.md','.py','.json','.txt'):continue
            dst=root/f.relative_to(src)
            dst.parent.mkdir(exist_ok=True)
            shutil.copyfile(f,dst)
    (root/'Arbeitsaufträge').mkdir()
    for profile in ('cuda','cpu'):
        install.configure(root,profile)
        cfg=json.loads((root/'Konfiguration/opencode.json').read_text('utf8'))
        assert cfg['mcp']['servers']['gx']['command'][-1]==str(root/'Werkzeuge/gx.py')
        assert cfg['providers']['lokal']['settings']['apiKey']==(root/'Konfiguration/lokal.key').read_text()
        assert ('-ngl 0' in (root/'Konfiguration/backend.txt').read_text())==(profile=='cpu')
        assert len(list(install.packages(profile,True)))>=14
    pkg=root/'mock.zip'
    with zipfile.ZipFile(pkg,'w') as archive:
        archive.writestr('folder/sample.exe',b'fixture')
    install.verify(pkg,hashlib.sha256(pkg.read_bytes()).hexdigest())
    try:install.verify(pkg,'0'*64)
    except ValueError:pass
    else:raise AssertionError('bad checksum accepted')
    missing = list(install.inputs(install.packages('cpu',True),True))
    assert not install.preflight(root,missing,False)
    page = (root/'Downloads/sources.html').read_text('utf8')
    assert page.count('href=') == len(missing) and 'vmlinuz-virt' in page
    assert '<script' not in page.lower()
    pkg.replace(root/'Downloads/mock.zip')
    check = hashlib.sha256((root/'Downloads/mock.zip').read_bytes()).hexdigest()
    assert install.preflight(root,[(Path('sample.exe'),check,'https://example.invalid/mock.zip','mock.zip')],False)
    assert (root/'sample.exe').read_bytes() == b'fixture'
    run(root,'tests/unit.py','--fixtures')
    run(root,'tests/fixtures.py')
    run(root,'tests/dbtest.py')
    run(root,'tests/dbgate.py')
    try:
        workflow(root)
    finally:
        if 'gx' in sys.modules:
            sys.modules['gx'].db.close()
        os.chdir(src)
