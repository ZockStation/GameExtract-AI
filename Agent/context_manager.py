from pathlib import Path
import os,json,sys,time,sqlite3,threading,subprocess as sp,http.server,http.client,urllib.request,uuid
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Werkzeuge'))
import flow,ledger,gxstore,contextlib
secret=(R/'Konfiguration/lokal.key').read_text().strip()
def backend(path,body):
    c=http.client.HTTPConnection('127.0.0.1',18491,timeout=600)
    c.request('POST',path,json.dumps(body).encode(),{'Authorization':'Bearer '+secret,'Content-Type':'application/json'})
    r=c.getresponse()
    if r.status!=200:raise ValueError((path,r.status,r.read(300)))
    return r
class Gate(http.server.BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_POST(self):
    g=self.server
    if g.stop.exists():
        g.fault='GX_DB_STOP'
        return self.send_error(400,'GX_DB_STOP')
    if self.path!='/v1/chat/completions' or self.headers.get('Authorization')!='Bearer '+g.token:return self.send_error(403)
    try:
        data=json.loads(self.rfile.read(int(self.headers['content-length'])))
        rendered=json.load(backend('/apply-template',data))['prompt']
        tokens=len(json.load(backend('/tokenize',dict(content=rendered,parse_special=True,add_special=True)))['tokens'])
        print('Kontext',tokens,'/ 32768',flush=True)
        if g.force and g.force():
            g.reason='Wechsel: Phasengrenze, Stillstand oder Testpunkt'
            return self.send_error(400,'GX context rotation')
        if tokens>=21500 or g.inject:
            g.reason=g.inject or 'Vorbeugender Wechsel'
            g.inject=''
            return self.send_error(400,'GX context rotation')
        data['max_tokens']=min(data.get('max_tokens') or 6144,6144)
        r=backend('/v1/chat/completions',data)
    except Exception as exc:
        g.fault=str(exc)[:350];return self.send_error(400,'Lokaler Serverfehler')
    self.send_response(200);self.send_header('Content-Type',r.getheader('Content-Type'));self.send_header('Connection','close');self.end_headers()
    while chunk:=r.read1(65536):self.wfile.write(chunk)
def context_error(s):
 return any(x in s.lower() for x in ('compaction.failed','compaction summary reached','context_length_exceeded','context window exceeded','context length exceeded','exceeds the available context'))
def supervise(job,info,test=False):
 state=R/'Projekte'/job.name/'werkzeugstand';state.mkdir(exist_ok=True,parents=True)
 stop=state/('db-stop-'+uuid.uuid4().hex)
 os.environ['GX_DB_STOP']=str(stop)
 try:
    with contextlib.closing(gxstore.connect(state/'stand.sqlite')) as db:
        return managed(job,info,test,state,db,stop)
 except gxstore.Blocked as e:
    print(e);return 4
def managed(job,info,test,state,db,stop):
 db.executescript('CREATE TABLE IF NOT EXISTS saves(seq INTEGER PRIMARY KEY,stamp REAL,tool TEXT,detail TEXT); CREATE TABLE IF NOT EXISTS files(n TEXT PRIMARY KEY, source TEXT, entry TEXT, digest TEXT);')
 ledger.import_saved(db,job,info)
 flow.setup(db,job,info)
 cfg=json.loads((R/'Konfiguration/opencode.json').read_text(encoding='utf8'))
 cfg['compaction']=dict(auto=False,background=False,buffer=11000,keep=dict(tokens=1024))
 g=http.server.ThreadingHTTPServer(('127.0.0.1',0),Gate);g.stop=stop;g.token=uuid.uuid4().hex
 cfg['providers']['lokal']['settings'].update(baseURL='http://127.0.0.1:%s/v1'%g.server_port,apiKey=g.token)
 cfg['agents']['gameextract']['system']+="""
SQL-Stand ist verbindlich. Keine alten Zähler oder Offsets übernehmen. Verwende gx_plan vor Phasenwechseln und regelmäßig für offene Aufgaben, Erkenntnisse und nächste Schritte. gx_progress für Zahlen, gx_inventory für vollständige TSV-Dateien (pair, asset, bulk, wav, error, sha256). Nach eigener Kandidatenauswahl gx_pending(manifest, count=40, match=Pfadteil) für noch nicht bearbeitete Paare. Fehler separat prüfen. Keine Zuordnungen oder langen Listen im Chat wiederholen. Keine erneute Inventur bei vorhandenem Manifest. Nach spätestens fünf Chargen gx_plan aktualisieren. Bei reiner Zwischenpause letzte Zeile GX_WEITER. Nur nach verifiziertem Abschluss GX_FERTIG. Blocker mit GX_BLOCKIERT melden."""
 config=state/'session.json';config.write_text(json.dumps(cfg,ensure_ascii=False),encoding='utf8')
 os.environ['OPENCODE_CONFIG']=str(config)
 threading.Thread(target=g.serve_forever,daemon=True).start()
 standard=cfg['agents']['gameextract']['system']
 stalls=errors=0
 try:
    for turn in range(5000):
        if db.in_transaction:raise RuntimeError('Offene Transaktion vor Sitzung')
        with gxstore.write(db):pass
        flow.sync(db,job)
        phase=flow.level(db)
        if phase>=8:print('Abschlussbericht:',flow.get(db,'report'));return 0
        cfg['agents']['gameextract']['system']=flow.briefing(db) if phase>=3 else standard
        config.write_text(json.dumps(cfg,ensure_ascii=False),encoding='utf8')
        before=flow.mark(db);g.reason=g.fault='';g.inject='compaction.failed: Compaction summary reached the output token limit' if test is True and turn==0 else ''
        decisions=db.execute('select count(decision) from tasks').fetchone()[0]
        idle=[before,0]
        def force():
            with contextlib.closing(sqlite3.connect(state/'stand.sqlite')) as check:
                mark=flow.mark(check)
                idle[:]=[mark,idle[1]+1 if mark==idle[0] else 0]
                return (phase>=3 and idle[1]>=6) or flow.level(check)!=phase or (test=='rotate' and check.execute('select count(decision) from tasks').fetchone()[0]>decisions)
        g.force=force
        status=flow.status(db) if phase>=3 else ledger.summary(db)
        prompt='game/ = '+info['game']+'\nVerbindlicher SQLite-Stand: '+json.dumps(status,ensure_ascii=False)+'\nAuftrag: '+info['task']
        if phase>=3:
            prompt='Verbindlicher Arbeitsstand: '+json.dumps(status,ensure_ascii=False)+'\n'+flow.relevant(info['task'],phase)
        if test is True and turn==0:prompt+=' Testlast'*12000
        cmd=[R/'Agent/opencode.exe','--standalone','run','--format','json','--title',job.name+' '+time.strftime('%H%M%S')]
        p=sp.Popen(cmd,cwd=job,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT)
        p.stdin.write(prompt.encode());p.stdin.close()
        sid='';answer='';err='';tail=''
        with (R/'Protokolle'/(job.name+'-sitzungen.jsonl')).open('ab') as log:
            for line in p.stdout:
                log.write(line);log.flush()
                tail=(tail+line.decode(errors='replace'))[-2500:]
                try:m=json.loads(line)
                except ValueError:continue
                sid=m.get('sessionID',sid)
                part=m.get('part',{});kind=m.get('type')
                if kind=='text':
                    answer=part.get('text','');print(answer[:1400],flush=True)
                if kind=='tool_use':print(part.get('tool'),part.get('state',{}).get('status'),flush=True)
                if kind=='error':err=str(m.get('error'))[:700]
        rc=p.wait()
        if stop.exists():
            print('GX_DB_STOP: Datenbanksperre. Kein weiterer Modellaufruf.');return 4
        if not g.reason and context_error(err or (tail if rc else '')):g.reason='compaction.failed'
        if not g.reason and not err and sid:
            f=state.parent/'daten/opencode/opencode.db'
            try:
                with contextlib.closing(sqlite3.connect(f.as_uri()+'?mode=ro',uri=True)) as oc:
                    row=oc.execute("select data from session_message where session_id=? and type='idle' order by seq desc limit 1",(sid,)).fetchone()
                    if row and context_error(row[0]):g.reason='compaction.failed'
                    elif row and json.loads(row[0]).get('outcome')=='failed':err=row[0][:600]
            except sqlite3.Error:pass
        reason=g.reason or g.fault or err or ('Exit '+str(rc) if rc else 'Antwort')
        with gxstore.write(db):db.execute('insert into gx_sessions(stamp,sid,status,detail) values(?,?,?,?)',(time.time(),sid,reason,answer[-900:]))
        print('Sitzung',sid,reason,flush=True)
        if not g.reason and (rc or err or g.fault):return 1
        flow.sync(db,job)
        if flow.level(db)>=8:print('Abschlussbericht:',flow.get(db,'report'));return 0
        if not g.reason and flow.level(db)>=3 and 'GX_BLOCKIERT' not in answer:
            g.reason='Phasenfortsetzung'
        if not g.reason and not answer.rstrip().endswith('GX_WEITER'):
            print('Abschluss gemeldet.' if answer.rstrip().endswith('GX_FERTIG') else 'Angehalten. Letzte Meldung prüfen. Kein bestätigter Abschluss.')
            return 0 if answer.rstrip().endswith('GX_FERTIG') else 2
        stalls=flow.rotate(db,sid,before)
        if test=='rotate' and turn>=3:
            return 0 if db.execute('select count(*) from rotations where after>before').fetchone()[0]>=3 else 3
        errors=errors+1 if context_error(reason) else 0
        if stalls>=3 or errors>=3:
            print('Sicherheitsstopp: drei Wechsel ohne messbaren Fortschritt oder drei Kontextfehler.');return 3
        print('Neuer Kontext mit gespeichertem Stand.',flush=True)
    return 3
 finally:
    g.shutdown();g.server_close()
