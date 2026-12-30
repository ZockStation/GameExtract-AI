import json,sqlite3,time,re,hashlib,os
from pathlib import Path
import gxstore
phases=['Inventur','Extraktion','Dekodierung','Sprachklassifizierung','Fehlernachbearbeitung','Qualitätskontrolle','Export','Abschlussbericht']
def init(db):
 db.executescript("""
 CREATE TABLE IF NOT EXISTS flow(k TEXT PRIMARY KEY,v TEXT);
 CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,src TEXT,pair TEXT,asset TEXT,wav TEXT,digest TEXT,asr TEXT,decision TEXT,evidence TEXT,qc TEXT,dest TEXT,attempts INTEGER DEFAULT 0, UNIQUE(src,pair));
 CREATE INDEX IF NOT EXISTS tasks_done ON tasks(decision,id);
 CREATE TABLE IF NOT EXISTS issues(kind TEXT,k TEXT,detail TEXT,attempts INTEGER,status TEXT DEFAULT 'offen',PRIMARY KEY(kind,k));
 CREATE TABLE IF NOT EXISTS milestones(k TEXT PRIMARY KEY,stamp REAL,detail TEXT);
 CREATE TABLE IF NOT EXISTS analyses(k TEXT PRIMARY KEY,detail TEXT,stamp REAL);
 CREATE TABLE IF NOT EXISTS rotations(stamp REAL,session TEXT,before INTEGER,after INTEGER,stalls INTEGER);
 """)
def get(db,k,default=''):
 r=db.execute('select v from flow where k=?',(k,)).fetchone()
 return r[0] if r else default
def put(db,k,v):db.execute('insert or replace into flow values(?,?)',(k,str(v)))
def done(db,k,msg=''):db.execute('insert or ignore into milestones values(?,?,?)',(k,time.time(),msg))
def issue(db,kind,key,detail,n=0):
 db.execute('insert or ignore into issues(kind,k,detail,attempts) values(?,?,?,?)',(kind,key,detail,n))
def phase(db,n):
 put(db,'phase',n)
 for i in range(n):done(db,'phase:'+str(i),phases[i])
def level(db):return int(get(db,'phase','0'))
def setup(db,job,info):
 init(db)
 if not get(db,'enabled'):
    task=info['task'].lower()
    put(db,'enabled',int(any(w in task for w in ('sprachklass','klassifiz','speech classif','voice classif')) and any(w in task for w in ('audio','sprach','dialog','voice','speech'))))
 if get(db,'enabled')!='1':return
 if not get(db,'seeded'):
    with gxstore.write(db):
        for tool,raw in db.execute("select tool,detail from saves where tool in ('pair_index','helper','transcribe','inspect_file')"):
            a=json.loads(raw)
            db.execute('insert or ignore into analyses values(?,?,?)',(hashlib.sha256(json.dumps([tool,a['args']],sort_keys=True).encode()).hexdigest(),raw,time.time()))
        put(db,'seeded',1)
        if not get(db,'phase'):put(db,'phase',0)
 sync(db,job)
def sync(db,job):
 if get(db,'enabled')!='1' or level(db)>=3:return
 if not db.execute('select 1 from gx_manifest limit 1').fetchone():return
 with gxstore.write(db):
    phase(db,1)
    for (raw,) in db.execute("select detail from saves where tool='pair_index'"):
        v=json.loads(raw)['result'];p=job/v['unresolved'][4:]
        if not p.is_file():raise ValueError('Ungeklärtes Manifest fehlt')
        with p.open(encoding='utf8') as f:
            for i,line in enumerate(f):issue(db,'Zuordnung',p.name+':'+str(i),line.strip())
    if db.execute('select 1 from gx_manifest m left join gx_audio a using(source,pair) where wav is null and error is null limit 1').fetchone():
        if db.execute('select 1 from gx_audio limit 1').fetchone():phase(db,2)
        return
    for src,pair,asset,wav,digest,err in db.execute('select source,pair,asset,wav,digest,error from gx_manifest join gx_audio using(source,pair) order by slot'):
        if err:issue(db,'Dekodierung',src+'|'+pair,err,1)
        elif wav:
            db.execute('insert or ignore into tasks(src,pair,asset,wav,digest) values(?,?,?,?,?)',(src,pair,asset,wav,digest))
    for raw, in db.execute("select detail from saves where tool='transcribe'"):
        v=json.loads(raw);db.execute('update tasks set asr=? where wav=? and asr is null',(v['result'].get('text',''),v['args']['source']))
    phase(db,3)
def mark(db):
 return db.execute("""select (select count(*) from milestones)+(select count(*) from gx_audio where wav is not null)+(select count(distinct source) from gx_manifest)+(select count(distinct source) from files where entry='')""").fetchone()[0]
def rotate(db,sid,before):
 with gxstore.write(db):
    after=mark(db)
    n=0 if after>before else int(get(db,'stalls','0'))+1
    put(db,'stalls',n);db.execute('insert into rotations values(?,?,?,?,?)',(time.time(),sid,before,after,n))
 return n
def status(db):
 n=level(db)
 total,asr,dec,qc,out=db.execute('select count(*),count(asr),count(decision),count(qc),count(dest) from tasks').fetchone()
 return dict(phase=phases[min(n,7)],gesamt=total,asr=asr,entschieden=dec,geprüft=qc,exportiert=out,offen=dict(db.execute("select kind,count(*) from issues where status!='gelöst' group by kind")),weiter=['Index erstellen','Kandidaten auswählen','gx_pending','gx_listen, dann gx_decide','gx_stage: Fehler separat protokollieren','gx_stage: WAV prüfen','gx_stage: Export','gx_stage: Bericht','GX_FERTIG'][n])
def briefing(db):
 n=level(db)
 if n==3:return """Nur Sprachklassifizierung. Rufe sofort gx_listen auf. Es liefert die nächsten offenen WAVs mit lokalem Parakeet-Text und Assetpfad. Danach gx_decide für diesen Batch. Beurteile jede Aufnahme selbst. E = verständlicher englischer Dialog, U = unklar (auch leere oder zweifelhafte Transkription), N = sicher nichtsprachlich oder kein englischer Dialog. Nie nur anhand von Namen ausschließen. Bei Halluzinationsverdacht U. Dann weiter mit gx_listen. Kein Inventar, kein Handbuch, keine Namensanalyse. Bei Wechsel GX_WEITER."""
 return "Nur aktueller Schritt. Rufe gx_stage auf. Wiederhole bis zum Phasenwechsel. Offene Fehler im Bericht ausdrücklich als Einschränkungen nennen. Erst nach Bericht GX_FERTIG."


def relevant(task,n):
 sections=re.split(r'(?m)(?=^## )',task)
 if len(sections)<4:return task
 tags={3:'klassifiz|sprach|dialog|aussch|einschr|regeln|sicher|vorgaben|sonder|anforder|stimme|speech|voice|criteria|constraints',4:'fehler|error|blocker|problem|einschr',5:'qualit|vollständ|kontroll|duplik|prüf|einschr',6:'ausgabe|export|ordner|wav|einschr',7:'bericht|report|abschluss|einschr'}
 selected=[s for s in sections if s.strip() and re.search(tags.get(n,'.'),s.splitlines()[0],re.I)]
 return '\n'.join(selected) if selected else task
