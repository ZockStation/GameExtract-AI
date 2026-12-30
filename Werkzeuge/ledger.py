import gxstore
import json,sqlite3,time,hashlib,wave,re
from pathlib import Path
def init(db):
 db.executescript("""
 CREATE TABLE IF NOT EXISTS gx_manifest(file TEXT,source TEXT,slot INTEGER,pair TEXT,asset TEXT,bulk TEXT,PRIMARY KEY(file,slot));
 CREATE INDEX IF NOT EXISTS gx_id ON gx_manifest(source,pair);
 CREATE TABLE IF NOT EXISTS gx_audio(source TEXT,pair TEXT,wav TEXT,digest TEXT,error TEXT,PRIMARY KEY(source,pair));
 CREATE TABLE IF NOT EXISTS gx_notes(id INTEGER PRIMARY KEY,stamp REAL,phase TEXT,open TEXT,findings TEXT,next TEXT);
 CREATE TABLE IF NOT EXISTS gx_sessions(id INTEGER PRIMARY KEY,stamp REAL,sid TEXT,status TEXT,detail TEXT);
 CREATE TABLE IF NOT EXISTS gx_meta(k TEXT PRIMARY KEY,v TEXT);
 """)
def register(db,j,v):
 f=v['result']['file'];index=v['args']['source']
 src=db.execute('select source from files where n=?',(index,)).fetchone()
 if not src:return
 with (j/f[4:]).open(encoding='utf8') as fp:
    for i,line in enumerate(fp):
        pair,a,b=line.rstrip('\r\n').split('\t',2)
        db.execute('insert or replace into gx_manifest values(?,?,?,?,?,?)',(f,src[0],i,pair,a,b))
def record(db,j,v,check=False):
 f=v['file'];p=j/f[4:]
 if not p.is_file():return
 a=db.execute('select source,entry from files where n=?',(v['source'],)).fetchone()
 b=db.execute('select source,entry from files where n=?',(v.get('bulk',''),)).fetchone()
 if not a or not b or a[0]!=b[0]:return
 if check:
    if hashlib.sha256(p.read_bytes()).hexdigest()!=v['sha256']:raise ValueError('Hash '+f)
    with wave.open(str(p)) as w:
        if w.getnframes()!=v['frames'] or w.getframerate()!=v['rate'] or w.getnchannels()!=v['channels']:raise ValueError(f)
 db.execute('insert or replace into gx_audio values(?,?,?,?,NULL)',(a[0],a[1]+'+'+b[1],f,v['sha256']))
def failed(db,src,k,msg):
 db.execute('insert or ignore into gx_audio values(?,?,NULL,NULL,?)',(src,k,msg))
def import_saved(db,j,info):
 init(db)
 if db.execute("select 1 from gx_meta where k='imported'").fetchone():return
 with gxstore.write(db):_import(db,j,info)
def _import(db,j,info):
 db.execute("insert or ignore into gx_meta values('original',?)",(json.dumps(info,ensure_ascii=False),))
 if db.execute("select 1 from gx_meta where k='imported'").fetchone():return
 for t,x in db.execute("select tool,detail from saves where tool in ('pair_index','soundwave','pair_batch') order by seq"):
    v=json.loads(x)
    if t=='pair_index':register(db,j,v)
    elif t=='soundwave':record(db,j,v['result'],True)
    else:
        z=db.execute('select source from gx_manifest where file=? limit 1',(v['manifest'],)).fetchone()
        if z:
            for k,result in v['results']:
                if not result.startswith('out/'):failed(db,z[0],k,result)
 # Recover failed individual pair calls not included in batch summaries.
 log=j.parents[1]/'Protokolle'/(j.name+'.jsonl')
 if log.is_file():
    for line in log.open(encoding='utf8'):
        try:
            e=json.loads(line)
            if 'call' in e:
                call=e['call'];continue
            if 'result' not in e or call['name'] not in ('pairs','pair_batch'):continue
            result=json.loads(e['result'])
            if isinstance(result,dict):result=result.get('results',[])
            for k,msg in result:
                if re.fullmatch('[a-f0-9]{24}[+][a-f0-9]{24}',k) and not msg.startswith('out/'):
                    failed(db,call['arguments']['source'],k,msg)
        except (NameError,KeyError,ValueError,TypeError,AttributeError):continue
 db.execute("insert into gx_meta values('imported','1')")

join=' from gx_manifest m left join gx_audio a using(source,pair) '
def summary(db):
 manifests=db.execute("select file,source,count(*),count(wav),count(error),sum(wav is null and error is null)"+join+"group by file,source").fetchall()
 n=db.execute('select phase,open,findings,next from gx_notes order by id desc limit 1').fetchone()
 c=db.execute("select detail from saves where tool='checkpoint' order by seq desc limit 1").fetchone()
 last=db.execute("select tool,detail from saves where tool in ('publish','helper','transcribe','pair_batch','Fehler','archive') order by seq desc limit 3").fetchall()
 return dict(manifests=manifests[:6],fields='Manifest,Archiv,gesamt,WAV,Fehler,offen',plan=n,checkpoint=json.loads(c[0])['result'] if c else None,last=[(t,d[:220]) for t,d in last],exports=db.execute("select count(*) from saves where tool='publish'").fetchone()[0])
def mark(db):
 return tuple(db.execute("select (select count(*) from gx_audio),(select count(*) from gx_manifest),(select count(*) from saves where tool in ('publish','archive','transcribe','soundwave','helper','locres','export')),(select count(*) from gx_notes)").fetchone())
