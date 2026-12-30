import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from start import *
import shutil,threading,hashlib,csv,wave
environment()
bind_job()
j=R/'Ergebnisse'/('Technik-'+time.strftime('%H%M%S'))
j.mkdir()
project(j,R/'Projekte/Pruefdaten')
def mem(pid):
    query='Get-CimInstance Win32_OperatingSystem | ForEach-Object {[int]($_.FreePhysicalMemory/1024)};'
    if pid:query+='[int]((Get-Process -Id '+str(pid)+').WorkingSet64/1MB)'
    return dict(gpu=sp.check_output(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu','--format=csv,noheader,nounits'],text=True).strip() if shutil.which('nvidia-smi') else 'CPU',ram_free_process_mib=sp.check_output(['powershell.exe','-NoProfile','-Command',query],text=True).split())
def chat(text,n=96):
    t=request('/v1/chat/completions',dict(model='qwen4',messages=[dict(role='user',content=text)],temperature=0,max_tokens=n,chat_template_kwargs=dict(enable_thinking=False)),timeout=900)
    print(t['choices'][0]['message']['content'][:200],t.get('timings'),t['usage'])
    return t
def agent(prompt,sid=None,interrupt=False):
    args=[oc,'--standalone','run','--format','json']
    if sid:args+=['--session',sid]
    else:args+=['--title',j.name]
    args+=[prompt]
    p=sp.Popen(args,cwd=j,stdout=sp.PIPE,stderr=sp.STDOUT)
    with (R/'Protokolle'/(j.name+'-dialog.jsonl')).open('ab') as f:
        for line in p.stdout:
            f.write(line);f.flush()
            try:m=json.loads(line)
            except Exception:print(line[:200]);continue
            sid=m.get('sessionID',sid)
            part=m.get('part',{})
            kind=m.get('type','')
            print(kind,part.get('tool',''),str(part.get('text') or part.get('state',{}).get('output') or m.get('error',''))[:260])
            if interrupt and part.get('tool','').endswith('checkpoint') and list(j.glob('*.txt')):
                print('TESTABBRUCH',sid)
                sp.run(['taskkill','/PID',str(p.pid),'/T','/F'],capture_output=True)
                p.wait();time.sleep(2);return sid
    print('Exit',p.wait(),sid)
    return sid
print('BEFORE',mem(None))
with backend() as proc:
    print('READY',mem(proc.pid))
    print('context',request('/props')['default_generation_settings']['n_ctx'])
    chat('Write a numbered list of 25 short facts about the decimal system.',128)
    print('ACTIVE',mem(proc.pid))
    if '--short' not in sys.argv:
        unit=' rot blau grün.'
        n=len(request('/tokenize',dict(content=unit*100))['tokens'])
        x=chat('Merke den Code BIRKE742. '+(unit*int(3000000/n))+' Welcher Code stand am Anfang? Gib nur den Code aus.',40)
        assert 'BIRKE742' in x['choices'][0]['message']['content']
    sid=agent('Technischer Test. Arbeite nur mit den Testdateien. Speichere zuerst mit gx_checkpoint den Text TEST-742. Zweiter Schritt ist eine Inventur des Ordners game.',interrupt=True)
    print('RESUME',sid)
    if sid:
        agent('Setze den abgebrochenen Test fort. Prüfe den gespeicherten Testcode durch Lesen der Textdatei in out. Inventarisiere game und prüfe Version.exe mit gx_inspect_file. Versuche anschließend zwingend zuerst gx_audio mit action decode auf game/probe_falsch.wav. Bei Fehler korrigiere den Namen anhand des Inventars selbst und dekodiere die richtige WAV mit gx_audio. Erzeuge für das Ergebnis mit gx_export genau eine Testzeile mit en=Hello, de=Hallo, id=T1, evidence=Test, timing=Test. Prüfe die CSV mit gx_verify. Melde Code und Ergebnis knapp. Keine weiteren Aufgaben.',sid)
    assert len(list(j.glob('*.csv')))==1
    for f in j.glob('*.csv'):
        rows=list(csv.reader(f.open(encoding='utf-8-sig',newline=''),delimiter=';'))
        assert rows[0]==['Audiodatei','Englischer Text','Deutscher Text'] and len(rows)==2 and rows[1][1:]==['Hello','Hallo']
        p=Path(rows[1][0]);assert p.parent==j
        with wave.open(str(p)) as w:assert w.getnframes()==16000
        assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads(f.with_suffix('.json').read_text(encoding='utf8'))[0]['audio']['sha256']
        print('INDEPENDENT CSV TEST PASSED',f)
    print('AFTER',mem(proc.pid))
