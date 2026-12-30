from pathlib import Path
import os,json,subprocess as sp,time,sys,socket,datetime,urllib.request,contextlib,ctypes,uuid
R=Path(__file__).resolve().parents[1]
C=R/'Konfiguration'
oc=R/'Agent/opencode.exe'
URL='http://127.0.0.1:18491'
def environment():
    os.chdir(R)
    for k in list(os.environ):
        if k.startswith(('OPENCODE_','LLAMA_ARG_','OPENAI_','ANTHROPIC_','MCP_','AZURE_OPENAI_')):del os.environ[k]
    for k,v in json.loads((C/'umgebung.json').read_text(encoding='utf8')).items():
        os.environ[k]=v.replace('{ROOT}',str(R))
    for k in ['HOME','APPDATA','LOCALAPPDATA','OPENCODE_CONFIG_DIR','CUDA_CACHE_PATH']:
        Path(os.environ[k]).mkdir(parents=True,exist_ok=True)
def bind_job():
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateJobObjectW.restype=ctypes.c_void_p
    job=ctypes.c_void_p(k.CreateJobObjectW(None,None))
    b=(ctypes.c_uint32*36)();b[4]=0x2000
    if not job or not k.SetInformationJobObject(job,9,ctypes.byref(b),144) or not k.AssignProcessToJobObject(job,ctypes.c_void_p(-1)):
        print('Hinweis: Bitte Oberfläche regulär schließen, automatische Prozessbereinigung nicht verfügbar.')
def request(endpoint,body=None,timeout=10):
    data=None if body is None else json.dumps(body).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(URL+endpoint,data,{'Content-Type':'application/json','Authorization':'Bearer '+(C/'lokal.key').read_text().strip()}),timeout=timeout))
@contextlib.contextmanager
def backend():
    with socket.socket() as test:test.bind(('127.0.0.1',18491))
    parts=sorted((R/'Modelle').glob('Qwen4-35B-A3B-UD-Q4_K_XL-*.gguf'))
    if [f.stat().st_size for f in parts]!=[25096552544,11520258240]:raise ValueError('Modell nicht vollständig')
    args=[R/'Backend'/(C/'profile.txt').read_text().strip()/'llama-server.exe','-m',parts[0]]+(C/'backend.txt').read_text().split()
    log=R/'Protokolle'/time.strftime('backend-%Y%m%d-%H%M%S.log')
    print('Qwen4 wird lokal geladen. Auf der Festplatte kann der erste Start mehrere Minuten dauern.',log)
    with log.open('ab') as stream:
        proc=sp.Popen(args,cwd=R,stdout=stream,stderr=sp.STDOUT,creationflags=sp.CREATE_NO_WINDOW)
        try:
            for i in range(900):
                if proc.poll()!=None:raise RuntimeError('Backend beendet. Siehe '+str(log))
                try:
                    if request('/health',timeout=2).get('status')=='ok':break
                except OSError:pass
                time.sleep(1)
            else:raise TimeoutError('Backend nicht bereit')
            print('Backend bereit.',proc.pid)
            yield proc
        finally:
            if proc.poll()==None:proc.terminate()
            proc.wait()
def project(job,game):
    os.environ['GX_GAME']=str(game)
    os.environ['GX_JOB']=str(job)
    os.environ['XDG_DATA_HOME']=str(R/'Projekte'/job.name/'daten')
    os.environ['XDG_STATE_HOME']=str(R/'Projekte'/job.name/'zustand')
    os.chdir(job)
def read_task_file(value):
    name=value.strip()
    if len(name)>1 and name[0]==name[-1] and name[0] in ('"',"'"):
        name=name[1:-1]
    path=Path(name)
    if path.suffix.casefold() not in ('.txt','.md'):
        raise ValueError('Bitte eine TXT- oder MD-Datei wählen.')
    if name.startswith(('\\','//')) or (path.drive and not path.is_absolute()):
        raise ValueError('Bitte einen lokalen Pfad angeben.')
    if not path.is_absolute():
        path=R/'Arbeitsaufträge'/path
    if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2,3):
        raise ValueError('Bitte eine lokale Datei wählen.')
    path=path.resolve(strict=True)
    if not path.is_file() or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2,3):
        raise ValueError('Keine lokale Datei.')
    data=path.read_bytes()
    if data.startswith((b'\xff\xfe\x00\x00',b'\x00\x00\xfe\xff')):
        enc='utf-32'
    elif data.startswith((b'\xff\xfe',b'\xfe\xff')):
        enc='utf-16'
    else:
        enc='utf-8-sig'
    try:
        text=data.decode(enc)
    except UnicodeDecodeError:
        if enc!='utf-8-sig':raise
        text=data.decode('cp1252')
        print('Datei als Windows-1252 gelesen.')
    if '\0' in text:raise ValueError('Bitte die Datei als UTF-8 speichern.')
    if not text.strip():raise ValueError('Die Auftragsdatei ist leer.')
    print('Auftrag geladen:',path,'|',len(text),'Zeichen')
    return text

def read_task():
    print('Kurzen Auftrag oder TXT-/MD-Pfad eingeben. Dateinamen ohne Pfad beziehen sich auf',R/'Arbeitsaufträge')
    print('/mehr = mehrzeilig | /datei = Pfad separat eingeben | Enter = nur UE-Analyse')
    while True:
        line=input('Auftrag: ')
        value=line.strip()
        if not value:return 'Nur Spiel- und Archivanalyse, nichts extrahieren.',False
        if value.casefold()=='/mehr':
            print('Text eingeben. Mit /ende auf einer eigenen Zeile abschließen. Leerzeilen bleiben erhalten.')
            lines=[]
            while True:
                row=input()
                if row=='/ende':break
                lines.append(row)
            text='\n'.join(lines)
            if text.strip():return text,True
            print('Kein Auftrag eingegeben.')
            continue
        if value.casefold().startswith('/text ') and value[6:].strip():return value[6:],False
        explicit=value.casefold()=='/datei'
        if explicit:value=input('TXT- oder MD-Datei: ').strip()
        candidate=value.strip('"\'')
        if explicit or Path(candidate).is_absolute() or candidate.casefold().endswith(('.txt','.md')):
            try:return read_task_file(value),True
            except (OSError,ValueError) as err:
                print('Datei konnte nicht geladen werden:',err)
                print('Erneut versuchen oder /text vor einen wörtlichen Kurzauftrag setzen.')
                continue
        return value,False

def send_task(job,info,continuing):
    sys.path.insert(0,str(R/'Agent'))
    import context_manager
    return context_manager.supervise(job,info)

def main():
    environment()
    print('GameExtract AI | UE4 und UE5 | lokal')
    if '--check' in sys.argv:
        return sp.call([oc,'--version'])
    if '--abnahme' in sys.argv:
        import runpy
        sys.argv=[str(R/'Agent/test.py')]
        runpy.run_path(sys.argv[0],run_name='__main__')
        return 0
    bind_job()
    prev=sorted((R/'Projekte').glob('*/auftrag.json'),reverse=True)
    for i,f in enumerate(prev[:15],1):print(i,f.parent.name,json.loads(f.read_text(encoding='utf8'))['game'])
    if len(sys.argv)==3 and sys.argv[1]=='--resume-id':
        selected=next(f for f in prev if f.parent.name==sys.argv[2])
        prev=[selected];value='1'
    else:value=input('Spielordner eingeben oder Nummer zum Fortsetzen: ').strip().strip('"')
    if not value:return 0
    resume=value.isdecimal()
    if resume:
        if not 1<=int(value)<=min(len(prev),15):raise ValueError('Nummer ungültig')
        f=prev[int(value)-1];job=R/'Ergebnisse'/f.parent.name
        info=json.loads(f.read_text(encoding='utf8'))
        game=Path(info['game']).resolve(strict=True)
        if str(game)!=info['game']:raise ValueError('Pfad geändert')
    else:
        if value.startswith(('\\','//')) or not Path(value).is_absolute():raise ValueError('Lokalen vollständigen Spielpfad angeben')
        game=Path(value).resolve(strict=True)
        if ctypes.windll.kernel32.GetDriveTypeW(game.anchor) not in (2,3) or game==Path(game.anchor) or game.is_relative_to(R) or R.is_relative_to(game) or not game.is_dir():raise ValueError('Bitte nur einen lokalen Spielordner auswählen')
        task,verbatim=read_task()
        key=time.strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:6]
        job=R/'Ergebnisse'/key
        job.mkdir()
        f=R/'Projekte'/key/'auftrag.json'
        f.parent.mkdir()
        info=dict(game=str(game),task=task)
        if verbatim:info["verbatim"]=True
        f.write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    project(job,game)
    print('Ergebnisordner',job)
    with backend():
        marker=f.parent/'gestartet'
        continuing=resume and marker.exists()
        marker.touch()
        return send_task(job,info,continuing)
if __name__=='__main__':
    try:sys.exit(main())
    except KeyboardInterrupt:print('Abgebrochen.')
    except Exception as e:print('Startfehler:',e);sys.exit(1)
