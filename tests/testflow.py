import sys,json,time,sqlite3,wave,hashlib
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'Agent'))
import start,context_manager as cm,flow
start.environment();start.bind_job()
j=start.R/'Ergebnisse'/('Phasentest-'+time.strftime('%H%M%S'));j.mkdir()
start.project(j,start.R/'Projekte/Pruefdaten')
info=dict(game=str(start.R/'Projekte/Pruefdaten'),task='Technische Sprachklassifizierung. Bearbeite genau eine Testaufnahme pro Sitzung. Nutze gx_listen(count=1) und gx_decide für diesen Batch. Keine weiteren Aufgaben.')
state=start.R/'Projekte'/j.name/'werkzeugstand';state.mkdir(parents=True)
db=cm.gxstore.connect(state/'stand.sqlite')
flow.init(db);flow.phase(db,3)
with wave.open(str(start.R/'Ergebnisse/Abnahme/speech.wav')) as w:
 data=w.readframes(w.getnframes());params=w.getparams()
for i in range(4):
 p=j/('sample%d.wav'%i)
 with wave.open(str(p),'wb') as w:w.setparams(params);w.writeframes(data+bytes(i*800))
 db.execute('insert into tasks(src,pair,asset,wav,digest) values(?,?,?,?,?)',('test',str(i),p.name,'out/'+p.name,hashlib.sha256(p.read_bytes()).hexdigest()))
db.close()
print(j)
with start.backend():
 rc=cm.supervise(j,info,'rotate')
 db=sqlite3.connect(state/'stand.sqlite')
 print(rc,db.execute('select * from rotations').fetchall(),db.execute('select id,length(asr),decision from tasks').fetchall())
 assert rc==0 and db.execute("select count(distinct session) from rotations where after>before").fetchone()[0]>=3 and db.execute('select count(decision) from tasks').fetchone()[0]>=3
 print('ABNAHME OK')
