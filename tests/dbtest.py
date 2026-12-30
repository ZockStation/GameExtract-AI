from pathlib import Path
import sys,time,os,json,subprocess as sp,sqlite3,concurrent.futures as cf,uuid,threading
R=Path.cwd()
sys.path.insert(0,str(R/'Werkzeuge'))
import gxstore,ledger
j=R/'Ergebnisse'/('DB-Test-'+uuid.uuid4().hex[:8]);j.mkdir()
state=R/'Projekte'/j.name/'werkzeugstand';state.mkdir(parents=True)
f=state/'stand.sqlite';stop=state/'stop'
os.environ.update(GX_JOB=str(j),GX_GAME=str(R/'Projekte/Pruefdaten'),GX_DB_STOP=str(stop))
(j/'in.txt').write_text('alpha\nbeta\n')
def call(p,op,**kw):
 print(json.dumps(dict(id=1,jsonrpc='2.0',method='tools/call',params=dict(name=op,arguments=kw))),file=p.stdin,flush=True)
 a=json.loads(p.stdout.readline())['result']
 return a['isError'],a['content'][0]['text']
workers=[]
try:
 for i in range(5):
    p=sp.Popen([sys.executable,'-I','-B','Werkzeuge/gx.py'],stdin=sp.PIPE,stdout=sp.PIPE,text=True,encoding='utf8')
    workers.append(p);assert not call(p,'progress')[0]
 db=gxstore.connect(f)
 print('WAL',db.execute('pragma journal_mode').fetchone(),db.execute('pragma busy_timeout').fetchone())
 def job(n):
    p=workers[n]
    for i in range(16):
        op,kw=[('checkpoint',dict(text=str((i,n)))),('read',dict(source='out/in.txt',offset=i%2)),('plan',dict(phase=str(n),open_tasks=str(i),findings='Test',next_step='next')),('progress',{})][i%4]
        err,out=call(p,op,**kw)
        assert not err,out
 with cf.ThreadPoolExecutor(5) as pool:
    db.execute('BEGIN');db.execute('select * from saves').fetchall()
    list(pool.map(job,range(5)))
    db.rollback()
    print('80 MCP calls with concurrent reader',db.execute('select count(*) from gx_notes').fetchone())
    assert db.execute('select count(*) from gx_notes').fetchone()[0]==20
    try:
        with gxstore.write(db):
            db.execute("delete from gx_notes")
            raise ValueError('rollback probe')
    except ValueError:pass
    assert not db.in_transaction and db.execute('select count(*) from gx_notes').fetchone()[0]==20
    db.execute('begin immediate')
    req=pool.submit(call,workers[0],'checkpoint',text='retry')
    time.sleep(.8);db.rollback()
    err,val=req.result();assert not err,val
    print('temporary lock OK')
    db.execute('begin immediate');ts=time.monotonic()
    err,val=call(workers[1],'checkpoint',text='persistent')
    assert err and stop.exists() and 'GX_DB_STOP' in val
    db.rollback()
    assert call(workers[2],'plan',phase='blocked',open_tasks='a',findings='b',next_step='c')[0]
    print('STOP',time.monotonic()-ts,val)
 print(db.execute('pragma integrity_check').fetchone())
 db.close()
finally:
 for p in workers:p.stdin.close();p.wait(timeout=10)
