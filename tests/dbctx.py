import sys,json,time,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'Agent'))
import start,context_manager as cm
start.environment();start.bind_job()
j=start.R/'Ergebnisse'/('Kontexttest-'+time.strftime('%H%M%S'));j.mkdir()
start.project(j,start.R/'Projekte/Pruefdaten')
info=dict(game=str(start.R/'Projekte/Pruefdaten'),task='Technische Abnahme ohne Spielanalyse. Speichere mit gx_plan genau die Phase Test, open_tasks keine, findings TEST-847, next_step fertig. Antworte danach ausschließlich GX_FERTIG.')
state=start.R/'Projekte'/j.name/'werkzeugstand';state.mkdir(parents=True)
db=cm.gxstore.connect(state/'stand.sqlite')
db.executescript('CREATE TABLE saves(seq INTEGER PRIMARY KEY,stamp REAL,tool TEXT,detail TEXT); CREATE TABLE files(n TEXT PRIMARY KEY, source TEXT, entry TEXT, digest TEXT);')
cm.ledger.import_saved(db,j,info)
cm.ledger.import_saved(db,j,info)
assert not db.in_transaction
db.close()
with start.backend():
 rc=cm.supervise(j,info,True)
 db=sqlite3.connect(start.R/'Projekte'/j.name/'werkzeugstand/stand.sqlite')
 print(rc,db.execute('select sid,status from gx_sessions').fetchall(),db.execute('select phase,findings from gx_notes').fetchall())
 assert rc==0 and db.execute("select count(distinct sid) from gx_sessions").fetchone()[0]>=2 and db.execute("select count(*) from gx_notes where findings like '%847%'").fetchone()[0]
 print('ABNAHME OK')
