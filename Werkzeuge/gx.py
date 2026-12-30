"""Local stdio MCP adapter. Only fixed operations. No eval or shell command input."""
import sys,os,re,json,subprocess as sp,hashlib,time,csv,wave,io,uuid,urllib.request,shutil,struct,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1]
J=Path(os.environ['GX_JOB']).resolve(strict=True)
G=Path(os.environ['GX_GAME']).resolve(strict=True)
assert J.parent == R/'Ergebnisse'
T=R/'Tools'
repak=T/'repak/repak.exe'
retoc=T/'retoc/retoc.exe'
vgm=T/'vgmstream/vgmstream-cli.exe'
ff=T/'ffmpeg/ffmpeg.exe'
ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
def path(name):
    prefix,_,rel=name.replace('\\','/').partition('/')
    root={'game':G,'out':J}[prefix]
    if ':' in rel or '..' in rel.split('/') or rel.startswith('/'): raise ValueError('Pfad gesperrt')
    p=(root/rel).resolve(strict=True)
    if not rel or not p.is_relative_to(root) or not p.is_file():raise ValueError('Keine erlaubte Datei')
    return p
def new(ext):
    if ext not in 'bin wav ogg flac wem mp3 opus aac m4a wma uasset ubulk uexp bulk bnk locres locmeta txt jsonl json csv srt vtt xml ini acb awb fsb adx bink bnk2 pck'.split():ext='bin'
    if shutil.disk_usage(J).free < 3*2**30:raise ValueError('Zu wenig freier Speicher')
    return J/(uuid.uuid4().hex+'.'+ext)
def log(**data):
    with (R/'Protokolle'/(J.name+'.jsonl')).open('a',encoding='utf8') as f:
        print(json.dumps(dict(time=time.time(),**data),ensure_ascii=False),file=f)
def run(args,out=None,env=None):
    if args[0] in (repak,retoc):
        # The pinned upstream loader fetches Oodle when the adjacent path is absent.
        # Reserve the name without shipping or downloading a proprietary DLL.
        marker=args[0].with_name('oo2core_9_win64.dll')
        if not marker.exists():marker.mkdir(exist_ok=True)
    log(argv=list(map(str,args)))
    result=sp.run(args,stdin=sp.DEVNULL,stdout=out or sp.PIPE,stderr=sp.PIPE,cwd=R/'Cache',timeout=600,env=env,creationflags=sp.CREATE_NO_WINDOW)
    if result.returncode:raise ValueError((result.stderr or result.stdout or b'Fehler')[-1800:].decode(errors='replace'))
    return (result.stdout or b'')[:5000].decode(errors='replace')
def name(p):return 'out/'+p.name
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def scan(area,match='',offset=0):
    root={'game':G,'out':J}[area]
    count=0; found=[]
    for base,dirs,files in os.walk(root):
        dirs[:]=sorted(d for d in dirs if not (Path(base)/d).stat(follow_symlinks=False).st_file_attributes & 1024)
        for file in sorted(files):
            p=Path(base)/file
            n=area+'/'+p.relative_to(root).as_posix()
            if match.casefold() in n.casefold() and not p.is_symlink():
                if offset<=count<offset+60:found.append([n,p.stat().st_size])
                count+=1
    return dict(total=count,files=found)
def inspect_file(source):
    p=path(source)
    if p.suffix.lower() not in ('.exe','.dll'):raise ValueError('exe/dll erwartet')
    return run([ps,'-NoProfile','-NonInteractive','-Command',"[Console]::OutputEncoding=[Text.Encoding]::UTF8;(Get-Item -LiteralPath $env:GX_FILE).VersionInfo | Select-Object ProductName,FileVersion,ProductVersion | ConvertTo-Json -Compress"],env=dict(os.environ,GX_FILE=str(p)))
def archive(source,action,entry='',extension='bin'):
    p=path(source); pak=p.suffix.lower()=='.pak'
    if not pak and p.suffix.lower()!='.utoc':raise ValueError('PAK oder UTOC erforderlich')
    args=[repak if pak else retoc,action]
    if action=='info':return run(args+[p])
    if action=='list':
        if not pak:args+=['--path','--size']
        extension='txt'
    elif action=='get':
        if not entry or entry.startswith('-'):raise ValueError('Eintrag fehlt')
    else:raise ValueError('Aktion unbekannt')
    q=new(extension)
    stage=R/'Cache'/(q.name+'.part')
    with stage.open('xb') as f:run(args+[p]+([entry] if action=='get' else []),f)
    stage.rename(q)
    if not q.stat().st_size:raise ValueError('Leere Ausgabe')
    return dict(file=name(q),size=q.stat().st_size,entry=entry)
def read(source,match='',offset=0,mode='text'):
    p=path(source)
    with p.open('rb') as f:
        if mode=='hex':f.seek(offset);return f.read(512).hex(' ')
        if mode=='strings':
            f.seek(offset);b=f.read(1024*1024)
            return [s.decode('ascii','replace').replace('\0','') for s in re.findall(rb'(?:[ -~]\x00){5,}|[ -~]{5,}',b) if match.lower().encode() in s.replace(b'\0',b'').lower()][:60]
        lines=[];n=0
        while b:=f.readline(65536):
            line=b.decode('utf-8-sig','replace')
            if match.casefold() in line.casefold():
                if n>=offset:lines.append(line[:1200])
                n+=1
                if len(lines)>=50:break
        return ''.join(lines)[:6500]
def audio(source,action):
    p=path(source)
    if action=='info':return run([vgm,'-m',p])
    if action=='decode':
        q=new('wav'); run([vgm,'-o',q,p])
    elif action=='ffmpeg':
        if p.suffix.lower() not in ('.wav','.flac','.mp3','.ogg','.opus','.aac','.wem','.m4a','.wma'):raise ValueError('Audioformat fehlt')
        q=new('wav')
        with p.open('rb') as f:
            a=sp.run([ff,'-nostdin','-v','error','-n','-protocol_whitelist','pipe','-i','pipe:0','-vn','-c:a','pcm_s16le',q],stdin=f,cwd=R/'Cache',capture_output=True,timeout=180)
            if a.returncode:raise ValueError(a.stderr.decode(errors='replace')[:1000])
    elif action=='verify':q=p
    else:raise ValueError(action)
    return wav(q)
def wav(q):
    with wave.open(str(q)) as w:
        frames=w.getnframes()
        if not frames:raise ValueError('Leeres WAV')
        w.setpos(frames-1)
        if len(w.readframes(1))!=w.getsampwidth()*w.getnchannels():raise ValueError('WAV abgeschnitten')
        return dict(file=name(q) if q.parent==J else (str(q.relative_to(G)) if q.is_relative_to(G) else q.name),sha256=sha(q),seconds=frames/w.getframerate(),rate=w.getframerate(),channels=w.getnchannels())
def transcribe(source):
    p=path(source)
    if p.parent!=J or p.suffix!='.wav':raise ValueError('Nur out/ WAV')
    wav(p)
    url='http://127.0.0.1:18492'
    with (R/'Protokolle'/'asr.log').open('ab') as f:
        proc=sp.Popen([T/'asr/audiocpp_server.exe','--config',R/'Konfiguration/asr.json','--no-ui'],cwd=R/'Cache',stdout=f,stderr=f,creationflags=sp.CREATE_NO_WINDOW)
        try:
            for i in range(90):
                time.sleep(1)
                if proc.poll()!=None:raise ValueError('ASR Startfehler')
                try:
                    if json.load(urllib.request.urlopen(url+'/health',timeout=2))['status']=='ok':break
                except OSError:pass
            else:raise TimeoutError('ASR Start')
            data=json.dumps(dict(model='parakeet',audio=str(p),language='en')).encode()
            return json.load(urllib.request.urlopen(urllib.request.Request(url+'/v1/audio/transcriptions/details',data,{'Content-Type':'application/json'}),timeout=180))
        finally:
            proc.terminate();proc.wait()

header=['Audiodatei','Englischer Text','Deutscher Text']
def export(rows):
    if not rows:raise ValueError('Keine Zeilen')
    data=[];meta=[];seen=set()
    for r in rows:
        p=path(r['file'])
        if p.parent!=J or p.suffix.lower()!='.wav':raise ValueError('Nur geprüfte out/ WAV')
        info=wav(p)
        if info['sha256'] in seen:raise ValueError('Doppeltes Audio im Stapel')
        seen.add(info['sha256'])
        for k in ('en','de','evidence','id'):
            if not r[k].strip():raise ValueError('Leer '+k)
        data.append([str(p),r['en'],r['de']])
        meta.append(dict(r,**{'audio':info}))
    q=new('csv')
    with q.open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';');writer.writerow(header);writer.writerows(data)
    with q.open(encoding='utf-8-sig',newline='') as f:
        if list(csv.reader(f,delimiter=';'))!=[header]+data:raise ValueError('CSV ungleich')
    with q.with_suffix('.json').open('x',encoding='utf8') as f:json.dump(meta,f,ensure_ascii=False,indent=2)
    return dict(csv=name(q),metadata=name(q.with_suffix('.json')),verified=len(data),sha256=sha(q))
def checkpoint(text):
    p=new('txt')
    with p.open('x',encoding='utf8') as f:f.write(text)
    return name(p)
def verify(source):
    q=path(source)
    if q.parent!=J or q.suffix!='.csv':raise ValueError('out/ CSV erforderlich')
    with q.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.reader(f,delimiter=';'))
    meta=json.loads(path(name(q.with_suffix('.json'))).read_text(encoding='utf8'))
    if rows[0]!=header or len(rows)!=len(meta)+1:raise ValueError('CSV-Struktur')
    for row,r in zip(rows[1:],meta):
        p=path(r['file'])
        if row!=[str(p),r['en'],r['de']] or wav(p)!=r['audio']:raise ValueError('Inkonsistente Daten')
    return dict(verified=len(meta),sha256=sha(q))
tools=[];ops={}
def add(fn,desc,params,required,extra=None):
    props={}
    for k in params.split():
        props[k]={'type':'integer','minimum':0} if k=='offset' else {'type':'string'}
    props.update(extra or {})
    tools.append(dict(name=fn.__name__,description=desc,inputSchema=dict(type='object',properties=props,required=required.split(),additionalProperties=False)))
    ops[fn.__name__]=fn
add(scan,'Python-Inventar, area game oder out, optional Teilstring match und Offset in Treffern, 60 pro Seite.','area match offset','area')
add(inspect_file,'PowerShell liest Windows-Versionsinfo einer EXE/DLL, ohne sie auszuführen.','source','source')
add(archive,'repak für pak und retoc für utoc. action info, list (liefert Textdatei) oder get (entry = PAK-Pfad bzw. Chunk-ID, extension ohne Punkt).','source action entry extension','source action')
add(read,'Modus mode text (offset in passenden Zeilen), hex oder strings (Byte-Offset). match ist ein Teilstring.','source match mode offset','source')
add(audio,'action info via vgmstream, decode via vgmstream zu WAV, ffmpeg als Alternative zu WAV, verify für PCM WAV mit SHA-256 und Dauer.','source action','source action')
add(transcribe,'Parakeet-TDT v3 englische Transkription einer out/ WAV lokal auf CPU.','source','source')
fields='file en de id evidence timing'.split()
add(export,'Drama 3 CSV plus Prüfprotokoll. file = out/...wav, evidence = Beleg, timing = Zeitkritikalität.','', 'rows',dict(rows=dict(type='array',items=dict(type='object',properties={k:dict(type='string') for k in fields},required=fields,additionalProperties=False))))
add(verify,'Python prüft CSV, Metadaten und WAV-Dateien erneut.','source','source')
add(checkpoint,'Arbeitsstand, offene Punkte und Belege als neue Textdatei speichern.','text','text')
def locres(source):
    p=path(source)
    if p.suffix.lower()!='.locres' or p.stat().st_size>256*2**20:raise ValueError('Nur locres bis 256 MiB')
    with p.open('rb') as f:
        def num(t='i'):return struct.unpack('<'+t,f.read(struct.calcsize('<'+t)))[0]
        def count():
            n=num()
            if not 0<=n<=2000000:raise ValueError('Anzahl ungültig')
            return n
        def string():
            length=num()
            if not length:return ''
            if abs(length)>4000000:raise ValueError('Stringlänge ungültig')
            raw=f.read(abs(length)*(2 if length<0 else 1))
            s=raw.decode('utf-16le' if length<0 else 'utf8')
            if not s.endswith('\0'):raise ValueError('Stringende fehlt')
            return s[:-1]
        def key():
            if v>=2:num()
            return string()
        if f.read(16)==struct.pack('<4I',0x7574140e,0xfc034a67,0x9d90154a,0x1b7f37c3):v=num('B')
        else:v=0;f.seek(0)
        if v>3:raise ValueError('Unbekannte locres-Version '+str(v))
        pool=[]
        if v:
            offset=num('q');pos=f.tell()
            if offset!=-1:
                f.seek(offset)
                for _ in range(count()):
                    pool.append(string())
                    if v>=2:num()
                f.seek(pos)
        expected=count() if v>=2 else None
        rows=[]
        for _ in range(count()):
            ns=key()
            for _ in range(count()):
                k=key();h=num('I')
                if v:
                    idx=num()
                    if not 0<=idx<len(pool):raise ValueError('Ungültiger Textindex')
                    text=pool[idx]
                else:text=string()
                rows.append(dict(namespace=ns,key=k,source_hash=h,text=text))
        if expected!=None and len(rows)!=expected:raise ValueError('Unvollständig')
    q=new('jsonl')
    with q.open('x',encoding='utf8') as f:
        for r in rows:print(json.dumps(r,ensure_ascii=False),file=f)
    return dict(file=name(q),version=v,count=len(rows),source_sha256=sha(p))
add(locres,'Liest Standard-UE-locres v0–3 und schreibt Namespace, Dialogschlüssel, Quellhash und Text als JSONL.','source','source')
def embedded(source,offset=0):
    p=path(source)
    if p.suffix.lower() not in ('.ubulk','.uexp','.uasset','.bin','.bnk','.wem','.bulk'):raise ValueError('Asset oder Chunk erwartet')
    with p.open('rb') as f:
        f.seek(offset);data=f.read(64*1024*1024)
    start=re.search(rb'RIFF....WAVE|OggS\x00\x02',data,re.S)
    if not start:raise ValueError('Kein RIFF/WAVE oder Ogg-BOS innerhalb von 64 MiB')
    i=start.start()
    if data[i:i+4]==b'RIFF':
        end=i+8+struct.unpack_from('<I',data,i+4)[0];ext='wav'
        if end>len(data) or end<=i+12:raise ValueError('Unvollständiges RIFF')
    else:
        end=i;ext='ogg'
        while True:
            if data[end:end+4]!=b'OggS':raise ValueError('Ogg unvollständig')
            eos=data[end+5]&4;n=data[end+26];end+=27
            end+=n+sum(data[end:end+n])
            if end>len(data):raise ValueError('Ogg abgeschnitten')
            if eos:break
    q=new(ext)
    with q.open('xb') as f:f.write(data[i:end])
    return dict(file=name(q),start=offset+i,next_offset=offset+end,sha256=sha(q))
add(embedded,'Ein eingebettetes RIFF/WAVE oder Ogg aus bereits als Sprachasset identifiziertem Chunk isolieren. Danach mit audio prüfen.','source offset','source')

# Local persistent tools. All user-supplied paths pass through path().
import ast,sqlite3,inspect,math,array
state=R/'Projekte'/J.name/'werkzeugstand'
state.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'Werkzeuge'))
import gxstore,ledger,atexit
db=gxstore.connect(state/'stand.sqlite')
atexit.register(db.close)
db.executescript("""
CREATE TABLE IF NOT EXISTS memo(k TEXT PRIMARY KEY, val TEXT, failures INTEGER);
CREATE TABLE IF NOT EXISTS files(n TEXT PRIMARY KEY, source TEXT, entry TEXT, digest TEXT);
CREATE TABLE IF NOT EXISTS saves(seq INTEGER PRIMARY KEY,stamp REAL,tool TEXT,detail TEXT);
""")
def save(tool,detail):
    with gxstore.write(db):_save(tool,detail)
def _save(tool,detail):
    if tool=='pair_index':ledger.register(db,J,detail)
    if tool=='soundwave':ledger.record(db,J,detail['result'])
    db.execute('insert into saves(stamp,tool,detail) values(?,?,?)',(time.time(),tool,json.dumps(detail,ensure_ascii=False)))
def key(fn,a):
    bound=inspect.signature(ops[fn]).bind(**a);bound.apply_defaults()
    args=dict(bound.arguments)
    if fn=='helper':
        args['vm_version']=1
        args['inputs']=[(n,path(n).stat().st_size,path(n).stat().st_mtime_ns) for n in (args.get('inputs') or [])]
    if fn=='archive' and args.get('action')=='get' and args['source'].lower().endswith('.utoc') and args['extension']=='bin':
        args['entry']=args['entry'].lower();args.pop('extension',None)
    sig=[]
    for field in ('source','bulk'):
        if args.get(field):
            p=path(args[field]);st=p.stat()
            sig.append((st.st_size,0 if p.parent==J else st.st_mtime_ns))
            if p.parent==J:
                args[field]=sha(p)
                if fn=='soundwave':
                    rec=db.execute('select source,entry from files where n=?',(a[field],)).fetchone()
                    sig.append(rec)
            if p.suffix.lower()=='.utoc' and p.with_suffix('.ucas').exists():
                s=p.with_suffix('.ucas').stat();sig.append((s.st_size,s.st_mtime_ns))
    return hashlib.sha256(json.dumps([fn,args,sig],sort_keys=True).encode()).hexdigest()
def remember(k,fn,a,v):
    if fn=='archive' and isinstance(v,dict):
        db.execute('insert or replace into files values(?,?,?,?)',(v['file'],a['source'],v['entry'],sha(path(v['file']))))
    db.execute('insert or replace into memo values(?,?,0)',(k,json.dumps(v)))
def bootstrap():
    if db.execute("select 1 from saves limit 1").fetchone():return
    f=R/'Protokolle'/(J.name+'.jsonl')
    if not f.exists():return
    a=None;ok=[]
    for line in f.open(encoding='utf8'):
        try:
            row=json.loads(line)
            if 'call' in row:
                call=row['call'];a=call['arguments'] if call['name']=='archive' else None
            if a and 'result' in row and not row.get('error'):
                v=json.loads(row['result'])
                if isinstance(v,dict) and 'file' in v and path(v['file']).stat().st_size==v['size'] and v.get('entry','')==a.get('entry',''):
                    with gxstore.write(db):remember(key('archive',a),'archive',a,v)
                    ok.append(v)
                a=None
        except (ValueError,OSError,KeyError,TypeError):a=None
    save('Import',ok)
bootstrap()
def progress():
    rows=db.execute('select seq,tool,detail from saves order by seq desc limit 6').fetchall()
    latest=db.execute("select detail from saves where tool='checkpoint' order by seq desc limit 1").fetchone()
    return dict(checkpoint=json.loads(latest[0])['result'] if latest else None,last=[(n,t,json.loads(d) if len(d)<1400 else d[:1400]) for n,t,d in rows],
        cached=db.execute('select entry,n from files order by rowid desc limit 14').fetchall())
def strip_seek(b):
    if not b.startswith(b'SEEK'):return b
    if len(b)<15 or b[4]!=0:raise ValueError('Unbekannte SEEK-Variante')
    count=struct.unpack_from('<I',b,11)[0]
    pos=15+2*count
    if not count or pos>=len(b):raise ValueError('Ungültige SEEK-Tabelle')
    return b[pos:]
def quality(q):
    result=wav(q)
    with wave.open(str(q)) as w:
        if w.getsampwidth()!=2:raise ValueError('PCM16 erforderlich')
        a=array.array('h',w.readframes(w.getnframes()))
        if len(a)!=w.getnchannels()*w.getnframes():raise ValueError('WAV unvollständig')
        result.update(peak=max(map(abs,a)),rms=round(math.sqrt(sum(x*x for x in a)/len(a)),2),frames=w.getnframes())
    if not result['peak']:raise ValueError('Nur Stille')
    return result
def soundwave(source,bulk='',codec='auto',rate=0,channels=0):
    def raw(n):
        p=path(n)
        if p.parent!=J or p.stat().st_size>128*1024**2:raise ValueError('Nur out/ Rohdaten bis 128 MiB je Datei')
        return p.read_bytes()
    b=raw(source);body=strip_seek(raw(bulk)) if bulk else b''
    pair=[]
    for n in (source,bulk):
        rec=db.execute('select source,entry,digest from files where n=?',(n,)).fetchone()
        if rec:
            if rec[2]!=sha(path(n)):raise ValueError('Quelldatei geändert')
            pair.append(rec)
    if bulk and len(pair)==2 and pair[0][0].lower().endswith('.utoc'):
        if pair[0][0]!=pair[1][0] or pair[0][1][:16]!=pair[1][1][:16]:raise ValueError('Verschiedene Paket-IDs')
    expected=None
    if codec=='pcm16':
        if not (8000<=rate<=192000 and 1<=channels<=8):raise ValueError('rate und channels erforderlich')
        data=body or strip_seek(b)
        if len(data)%(2*channels):raise ValueError('Unvollständiger Frame')
        q=new('wav')
        with wave.open(str(q),'wb') as w:w.setparams((channels,2,rate,0,'NONE',''));w.writeframes(data)
        return quality(q)
    if codec!='auto':raise ValueError('codec auto oder pcm16')
    signatures=[(b'ABEU','binka'),(b'UE4OPUS\0','ue4opus'),(b'UEOPUS\0\0','ueopus'),(b'RIFF','wav'),(b'OggS\0\x02','ogg'),(b'fLaC','flac')]
    hits=[(b.find(m),ext) for m,ext in signatures if m in b]
    if not hits and body:
        b,body=body,b''
        hits=[(b.find(m),ext) for m,ext in signatures if m in b]
    if not hits:raise ValueError('Header fehlt. SEEK allein genügt nicht. SoundWave-Export als source und zugehörige BulkData als bulk angeben.')
    i,ext=min(hits);h=b[i:]
    if ext=='binka':
        if len(h)<28 or h[4]!=1:raise ValueError('Binka-Version unbekannt')
        hz,frames=struct.unpack_from('<II',h,8);expected=(hz,h[5],frames)
        size=struct.unpack_from('<I',h,20)[0]
        head=28+2*struct.unpack_from('<H',h,24)[0]
        if head>len(h) or not (8000<=hz<=192000 and 1<=h[5]<=8 and 0<frames<=hz*3600):raise ValueError('ABEU-Felder ungültig')
        data=h[:head]+body if body else h[:size]
        if len(data)<head+4 or data[head:head+2]!=b'\x99\x99':raise ValueError('Bink-Frame fehlt')
        # UE retains the original byte count after moving its seek table into BulkData.
        if size!=len(data):
            if not bulk or size-len(data)!=len(raw(bulk))-len(body)-15:raise ValueError('Bink-Daten unvollständig, weitere Chunks prüfen')
    elif ext=='wav':
        if h[8:12]!=b'WAVE':raise ValueError('RIFF ohne WAVE')
        size=8+struct.unpack_from('<I',h,4)[0]
        data=(h+body)[:size]
        if len(data)!=size:raise ValueError('RIFF unvollständig')
    else:
        if body:raise ValueError('Geteilte Nicht-Bink-Streams benötigen ein vollständiges Codec-Paket')
        data=h
    with __import__('tempfile').TemporaryDirectory(dir=R/'Cache') as td:
        src=Path(td)/('audio.'+ext);src.write_bytes(data)
        q=new('wav');tmp=Path(td)/'test.wav'
        try:run([vgm,'-i','-o',tmp,src])
        except ValueError:
            if ext not in ('ogg','wav','flac'):raise
            run([ff,'-v','error','-nostdin','-protocol_whitelist','file','-f',ext,'-i',src,'-c:a','pcm_s16le','-y',tmp])
        info=quality(tmp)
        if expected and expected!=(info['rate'],info['channels'],info['frames']):raise ValueError('Bink-Sollwerte stimmen nicht')
        tmp.rename(q)
    return dict(info,file=name(q),codec=ext,source=source,bulk=bulk)

def helper(language,source='',script='',inputs=None):
    if language not in ('python','powershell') or not script.strip():raise ValueError('language python oder powershell und script erforderlich')
    names=([source] if source else [])+list(inputs or [])
    files=[path(n) for n in names]
    if language=='python':
        pre="from pathlib import Path\nimport os,sys\ninputs=[Path('/input')/str(i) for i in range("+str(len(files))+")]\n"
        if files and re.search(r'\blines\b',script) and not re.search(r'(?m)^lines\s*=\s*(?!.*\blines\b)\S',script):
            pre+="lines=inputs[0].read_text(encoding='utf-8-sig').splitlines()\n"
        if re.fullmatch(r'(?:lines = [^\n]+\n?)+',script.strip()):script+="\nprint('\\n'.join(map(str,lines)))"
    else:
        pre="$ErrorActionPreference='Stop'\n$inputs=@("+','.join("'/input/%d'"%i for i in range(len(files)))+")\n"
        if files and all(re.fullmatch(r'(?:Sort-Object -Unique|Select-Object -First \d+|Select-String -SimpleMatch .+)',s) for s in script.splitlines()):
            script="Get-Content /input/0 | "+' | '.join(script.splitlines())
    code=pre+script
    if len(code.encode())>65536:raise ValueError('Skript zu groß')
    s=state/(uuid.uuid4().hex+'.script.txt')
    with s.open('x',encoding='utf8') as f:f.write(code)
    import runpy
    result=runpy.run_path(str(R/'Werkzeuge/VM/host.py'))['execute'](code,language,files)
    q=new('txt')
    with q.open('xb') as f:f.write(result)
    return dict(script=s.name,file=name(q),size=len(result),preview=result[:1100].decode(errors='replace'))

def pair_index(source,match=''):
    p=path(source)
    if p.parent!=J or p.suffix!='.txt':raise ValueError('out/ retoc-Liste erforderlich')
    groups={};filtertext=match.replace('\\','/').casefold()
    rx=re.compile(r'\b([a-f0-9]{24})\s+(ExportBundleData|BulkData)\s+([0-9]+)\s+(.+)$',re.I)
    with p.open(encoding='utf-8-sig',errors='replace') as f:
        for line in f:
            m=rx.search(line.rstrip())
            if not m:continue
            chunk,kind,size,asset=m.groups();chunk=chunk.lower()
            norm=asset.replace('\\','/').casefold()
            stem=re.sub(r'\.(uasset|umap|ubulk|uexp|uptnl)$','',norm)
            if filtertext not in stem:continue
            k=(chunk[:16],stem)
            bucket=groups.setdefault(k,[{},{}])
            bucket[int(kind.lower()=='bulkdata')][chunk]=asset
    q=new('txt');u=new('txt');total=0
    with q.open('x',encoding='utf8') as good,u.open('x',encoding='utf8') as bad:
        for (pkg,stem),(a,b) in sorted(groups.items()):
            if len(a)==len(b)==1 and stem and next(iter(a))!=next(iter(b)):
                print(next(iter(a))+'+'+next(iter(b)),next(iter(a.values())),next(iter(b.values())),sep='\t',file=good);total+=1
            else:print(json.dumps([pkg,stem,a,b],ensure_ascii=False),file=bad)
    return dict(file=name(q),unresolved=name(u),pairs=total,unclear=len(groups)-total,notice='Technische Kandidaten, keine Klassifikation. Pfade und Assettyp prüfen.')
def pair_batch(source,manifest,offset=0,count=10):
    p=path(manifest)
    if p.parent!=J or not 1<=count<=20 or offset<0:raise ValueError('out/ Manifest, offset>=0, count 1–20')
    import itertools
    with p.open(encoding='utf8') as f:ids=[s.split('\t')[0].strip() for s in itertools.islice(f,offset,offset+count)]
    if not ids:return dict(end=True)
    results=pairs(source,ids)
    save('pair_batch',dict(manifest=manifest,offset=offset,results=results))
    return dict(results=results,next_offset=offset+len(results))
def manual(topic='all'):
    doc=(R/'Werkzeuge/Audio.md').read_text(encoding='utf8')
    specs='\n'.join('gx_'+t['name']+str(inspect.signature(ops[t['name']]))+' '+t['description'] for t in tools)
    if topic in ('tools','schema'):return specs
    if topic in ('all','',None,'manual','gx_manual'):return doc+'\n'+specs
    return '\n'.join(s for s in (doc+'\n'+specs).splitlines() if topic.lower().removeprefix('gx_') in s.lower()) or specs
add(pair_index,'Erstelle TSV-Kandidaten aus vorhandener retoc-Liste: Paket-ID UND gleicher Assetpfad. match optionaler Pfadteil.','source match','source')
add(pair_batch,'Dekodiere gewählten TSV-Bereich aus pair_index: source=game/...utoc, manifest=out/...txt, offset ab 0, count bis 20.','source manifest offset','source manifest',dict(count=dict(type='integer')))

def dispatch(fn,a):
    if flow.level(db)>=3:
        if fn=='progress':return flow.status(db)
        if fn not in ('listen','decide','stage'):return flow.status(db)
        return ops[fn](**a)
    if fn=='progress':return ledger.summary(db)
    if fn=='manual':
        k='manual:'+str(a.get('topic','all'))
        if flow.get(db,k):return 'Bereits abgerufen. Nutze topic für gezielte Hilfe.'
        flow.put(db,k,1)
    if fn in ('inventory','pending','plan','manual','progress','verify','pairs','pair_batch'):return ops[fn](**a)
    if fn in ('scan','manual','helper','inspect_file','inventory','read'):
        sig=hashlib.sha256(json.dumps([fn,a],sort_keys=True).encode()).hexdigest()
        prior=db.execute('select detail from analyses where k=?',(sig,)).fetchone()
        if prior:
            cached=json.loads(prior[0])['result']
            if fn=='helper' and (J/cached['file'][4:]).exists():return cached
            if fn in ('scan','manual','inspect_file'):return dict(bereits_geprüft=True,weiter='SQLite-Stand nutzen',cache=sig[:12])
    k=key(fn,a)
    row=db.execute('select val,failures from memo where k=?',(k,)).fetchone()
    if row:
        value=json.loads(row[0])
        if row[1]>=2:raise ValueError('Wiederholung gesperrt. '+str(value)[:300]+' | gx_manual, gx_progress oder andere Eingabe prüfen.')
        if not row[1]:
            n=value.get('file') if isinstance(value,dict) else None
            if fn=='publish':return publish(**a)
            if fn=='checkpoint':n=value
            if fn=='export':n=value['csv']
            if not n or (J/n[4:]).is_file():
                log(reused=k)
                return value
    try:
        v=ops[fn](**a)
        if fn=='read' and not v:raise ValueError('Keine Treffer. Filter oder Offset ändern.')
    except (gxstore.Blocked,sqlite3.Error):raise
    except Exception as e:
        with gxstore.write(db):
            db.execute('insert or replace into memo values(?,?,?)',(k,json.dumps(str(e)),1+(row[1] if row else 0)))
            _save('Fehler',dict(tool=fn,reason=str(e)[:400]))
        raise
    with gxstore.write(db):
        if fn in ('scan','manual','helper','inspect_file','read'):
            db.execute('insert or replace into analyses values(?,?,?)',(sig,json.dumps(dict(args=a,result=v)),time.time()))
        remember(k,fn,a,v)
        if fn!='read':_save(fn,dict(args=a,result=v))
    return v
def pairs(source,ids):
    if not 1<=len(ids)<=20:raise ValueError('1 bis 20 explizite ID-Paare')
    out=[]
    for item in ids:
        try:
            a,b=item.lower().split('+')
            if not re.fullmatch('[0-9a-f]{24}',a) or not re.fullmatch('[0-9a-f]{24}',b) or a[:16]!=b[:16] or a==b:raise ValueError('Paket-IDs prüfen')
            prior=db.execute('select wav,digest from gx_audio where source=? and pair=?',(source,item.lower())).fetchone()
            if prior and prior[0] and (J/prior[0][4:]).exists() and sha(path(prior[0]))==prior[1]:
                out.append([item,prior[0]]);continue
            paths=[dispatch('archive',dict(source=source,action='get',entry=n))['file'] for n in (a,b)]
            out.append([item,dispatch('soundwave',dict(source=paths[0],bulk=paths[1]))['file']])
        except (gxstore.Blocked,sqlite3.Error):raise
        except Exception as e:
            with gxstore.write(db):ledger.failed(db,source,item.lower(),str(e)[:350])
            out.append([item,str(e)[:240]])
            if sum(not x[1].startswith('out/') for x in out)>=2:break
    return out
add(soundwave,'UE SoundWave zu WAV. source=out/ ExportBundle, bulk=out/ passende BulkData. BINKA ABEU + SEEK, vollständige UE Opus, RIFF, Ogg, FLAC. codec=pcm16 nur mit rate und channels.','source bulk codec','source',dict(rate=dict(type='integer'),channels=dict(type='integer')))
add(pairs,'Nur selbst identifizierte IoStore-Audiopaare. source=game/...utoc, ids Liste von 24HexExport+24HexBulk. Cache und WAV-Prüfung automatisch.','','source ids',dict(source=dict(type='string'),ids=dict(type='array',items=dict(type='string'))))
add(progress,'Letzte dauerhafte Checkpoints und archivierte Ausgaben anzeigen.','','')
add(manual,'Vollständige Werkzeughilfe. Ohne Argumente aufrufen.','topic','')
add(helper,'Isolierte Linux-VM. Freie mehrzeilige Python- oder PowerShell-Skripte. Dateien source und inputs als /input/0 usw. stdout oder result.txt.','language source script','language script',dict(inputs=dict(type='array',items=dict(type='string'))))

def publish(folder,filename,source='',text=''):
    if not re.fullmatch(r'0[1-9]_[\w-]{1,60}|Temp',folder):raise ValueError('01_... bis 09_... oder Temp')
    if not re.fullmatch(r'[\w -][\w .-]{0,135}\.(?:wav|txt|md|json|jsonl|csv|tsv)',filename) or Path(filename).is_reserved():raise ValueError('Sicherer Dateiname erforderlich')
    if not G.name or not re.fullmatch(r'[\w .()-]+',G.name):raise ValueError('Spielordnername')
    base=R/'Projekte'/G.name
    if not base.exists():
        base.mkdir()
        (base/'.gx-job').write_text(J.name,encoding='utf8')
    if base.resolve()!=base or not (base/'.gx-job').is_file() or (base/'.gx-job').read_text(encoding='utf8')!=J.name:raise ValueError('Fremdes Projekt gesperrt')
    d=base/folder
    d.mkdir(exist_ok=True)
    if d.resolve()!=d:raise ValueError('Umleitung gesperrt')
    q=d/filename
    if source and not text:
        p=path(source)
        if p.parent!=J or p.suffix!=q.suffix:raise ValueError('Nur eigene Ausgabe desselben Typs')
        if q.suffix=='.wav':quality(p)
        data=p.read_bytes()
    elif text and not source and q.suffix!='.wav':data=text.encode('utf8')
    else:raise ValueError('Genau source oder text')
    digest=hashlib.sha256(data).hexdigest()
    if q.exists():
        if q.resolve()!=q or sha(q)!=digest:raise ValueError('Namenskonflikt, neue ID verwenden')
    else:
        with q.open('xb') as f:f.write(data)
    if sha(q)!=digest:raise ValueError('Kopie prüfen')
    return dict(destination=str(q),sha256=digest)
add(publish,'Geprüfte Kopie aus out/ oder neuer Bericht unter Projekte/<Spielordner>/<folder>. Keine Überschreibung.','folder filename source text','folder filename')



import sys
sys.path.insert(0,str(R/'Werkzeuge'))
import ledger
ledger.init(db)
def plan(phase,open_tasks,findings,next_step):
    if any(len(x)>550 for x in [phase,open_tasks,findings,next_step]):raise ValueError('Maximal 550 Zeichen je Feld')
    data=(phase,open_tasks,findings,next_step)
    if db.execute('select phase,open,findings,next from gx_notes order by id desc limit 1').fetchone()!=data:
        ref=checkpoint('\n'.join(data))
        with gxstore.write(db):
            db.execute('insert into gx_notes(stamp,phase,open,findings,next) values(?,?,?,?,?)',(time.time(),*data))
            _save('checkpoint',dict(args=dict(text='\n'.join(data)),result=ref))
    return 'Gesichert'
def inventory(manifest,status='all'):
    where={'all':'1','pending':'wav is null and error is null','decoded':'wav is not null','failed':'error is not null'}[status]
    q=new('txt');n=0
    with q.open('x',encoding='utf8') as f:
        for row in db.execute('select pair,asset,bulk,wav,error,digest'+ledger.join+'where file=? and '+where+' order by slot',(manifest,)):
            print('\t'.join(str(x or '').replace('\n',' ').replace('\t',' ') for x in row),file=f);n+=1
    return dict(file=name(q),rows=n,columns='pair asset bulk wav error sha256')
def pending(manifest,count=20,match=''):
    if not 1<=count<=80:raise ValueError('1-80')
    rows=db.execute("select source,pair"+ledger.join+"where file=? and wav is null and error is null and instr(lower(asset),lower(?))>0 order by slot limit ?",(manifest,match,count)).fetchall()
    if not rows:return dict(end=True,filter=match)
    results=[]
    for i in range(0,len(rows),20):
        part=rows[i:i+20]
        items=pairs(part[0][0],[x[1] for x in part])
        results+=items
        if len(items)<len(part):break
    save('pair_batch',dict(manifest=manifest,results=results,filter=match))
    return dict(attempted=len(results),decoded=sum(x[1].startswith('out/') for x in results),state=ledger.summary(db)['manifests'])
add(plan,'Dauerhafter Kurzstand: Phase, offene Aufgaben, Erkenntnisse, nächster Schritt. Je maximal 550 Zeichen.','phase open_tasks findings next_step','phase open_tasks findings next_step')
add(inventory,'Vollständiger TSV-Status aus SQLite: all, decoded, pending oder failed. Für gx_helper.','manifest status','manifest')
add(pending,'Nur eigenständig ausgewählte Kandidaten: nächste offene Paare des Manifests, optional Pfadfilter match. Überspringt WAV und Fehler. 1-80.','manifest match','manifest',dict(count=dict(type='integer')))



import flow,contextlib
flow.init(db)
@contextlib.contextmanager
def asr_batch():
    import socket
    with socket.socket() as test:test.bind(('127.0.0.1',18492))
    url='http://127.0.0.1:18492'
    with (R/'Protokolle'/'asr.log').open('ab') as f:
        proc=sp.Popen([T/'asr/audiocpp_server.exe','--config',R/'Konfiguration/asr.json','--no-ui'],cwd=R/'Cache',stdout=f,stderr=f,creationflags=sp.CREATE_NO_WINDOW)
        try:
            for i in range(90):
                time.sleep(1)
                if proc.poll()!=None:raise ValueError('ASR Startfehler')
                try:
                    if json.load(urllib.request.urlopen(url+'/health',timeout=2))['status']=='ok':break
                except OSError:pass
            else:raise TimeoutError('ASR Start')
            def speech(p):
                if proc.poll()!=None:raise ValueError('ASR beendet')
                import tempfile
                with tempfile.TemporaryDirectory(dir=R/'Cache') as td:
                    q=Path(td)/'mono.wav'
                    run([ff,'-nostdin','-v','error','-i',p,'-ac','1','-ar','16000','-c:a','pcm_s16le',q])
                    data=json.dumps(dict(model='parakeet',audio=str(q),language='en')).encode()
                    with urllib.request.urlopen(urllib.request.Request(url+'/v1/audio/transcriptions/details',data,{'Content-Type':'application/json'}),timeout=45) as reply:
                        return json.load(reply)['text'].strip()
            yield speech
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait()
def listen(count=8):
    if flow.level(db)!=3:return flow.status(db)
    if not 1<=count<=10:raise ValueError('count 1-10')
    current=flow.get(db,'batch')
    if current:
        ids=json.loads(current)
    else:
        ids=[r[0] for r in db.execute('select id from tasks where decision is null order by id limit ?',(count,))]
    if not ids:
        with gxstore.write(db):flow.phase(db,4)
        return flow.status(db)
    with contextlib.ExitStack() as stack:
        speech=None;items=[]
        for i in ids:
            asset,n,digest,text,tries=db.execute('select asset,wav,digest,asr,attempts from tasks where id=?',(i,)).fetchone()
            if text is None:
                same=db.execute('select asr from tasks where digest=? and asr is not null and asr!="" limit 1',(digest,)).fetchone()
                if same:text=same[0]
                else:
                    if speech is None:speech=stack.enter_context(asr_batch())
                    while tries<2:
                        try:
                            p=path(n)
                            if sha(p)!=digest:raise ValueError('Hashabweichung')
                            text=speech(p);break
                        except (OSError,ValueError,KeyError,sp.SubprocessError) as e:
                            tries+=1
                            with gxstore.write(db):
                                db.execute('update tasks set attempts=? where id=?',(tries,i))
                                if tries>=2:flow.issue(db,'ASR',str(i),str(e),tries)
                    if text is None:text=''
                with gxstore.write(db):
                    db.execute('update tasks set asr=? where id=?',(text,i))
                    flow.done(db,'asr:'+str(i))
            items.append([i,asset[-95:],text[:340],len(text)>340])
    with gxstore.write(db):flow.put(db,'batch',json.dumps(ids))
    return dict(batch=ids[0],required_labels=len(ids),required_reasons=len(ids),format='id, Asset, Parakeet, gekürzt (bei Kürzung U)',items=items)
def decide(batch,labels,reasons):
    ids=json.loads(flow.get(db,'batch','[]'))
    labels=re.sub(r'[\s,;]','',labels.strip().upper())
    if len(ids)==1 and len(reasons)>1:reasons=[' '.join(reasons)]
    if not ids or str(ids[0])!=str(batch) or len(labels)!=len(ids) or len(reasons)!=len(ids) or not re.fullmatch('[EUN]+',labels):raise ValueError(f'Erwartet: batch={ids[:1]}, genau {len(ids)} Buchstaben und genau {len(ids)} Begründungen. Erhalten: {len(labels)} Buchstaben, {len(reasons)} Begründungen. Nur gx_decide korrigieren.')
    with gxstore.write(db):
        if json.loads(flow.get(db,'batch','[]'))!=ids:raise ValueError('Batch bereits bearbeitet')
        for i,label,why in zip(ids,labels,reasons):
            text=db.execute('select asr from tasks where id=?',(i,)).fetchone()[0]
            if not isinstance(why,str) or len(why.strip())<3:raise ValueError('Begründung je Aufnahme erforderlich')
            if not text or len(text)>340 or (label=='E' and not re.search('[a-zA-Z]',text)):label='U'
            db.execute('update tasks set decision=?,evidence=? where id=? and decision is null',(label,why[:500],i))
            flow.done(db,'class:'+str(i))
        flow.put(db,'batch','')
        if not db.execute('select 1 from tasks where decision is null limit 1').fetchone():flow.phase(db,4)
    return flow.status(db)
def stage():
    n=flow.level(db)
    if n==4:
        # Keep unresolved cases visible and export their full technical provenance.
        q=new('jsonl')
        with q.open('x',encoding='utf8') as f:
            for row in db.execute('select kind,k,detail,attempts,status from issues'):
                print(json.dumps(row,ensure_ascii=False),file=f)
        with gxstore.write(db):
            flow.put(db,'issue_list',name(q));flow.phase(db,5)
    elif n in (5,6):
        where="qc is null" if n==5 else "decision in ('U','E') and dest is null and qc!='Fehler'"
        rows=db.execute('select id,wav,asset,pair,digest,decision,evidence,asr from tasks where '+where+' order by id limit 50').fetchall()
        for i,w,asset,pair,digest,label,why,text in rows:
            try:
                if n==5:
                    info=quality(path(w))
                    if info['sha256']!=digest or not why or (label=='E' and not text):raise ValueError('Nachweis fehlt oder Hash falsch')
                    value=json.dumps(info);field='qc'
                else:
                    filename=re.sub(r'[^\w-]','_',Path(asset).stem)[:68]+'_'+pair[:24]+'_'+str(i)+'.wav'
                    value=publish('02_Englische_Sprachdateien' if label=='E' else '03_Unklare_Audiodateien',filename,w)['destination'];field='dest'
            except (OSError,ValueError,wave.Error,EOFError) as e:
                with gxstore.write(db):
                    flow.issue(db,flow.phases[n],str(i),str(e),1)
                    db.execute("update tasks set qc='Fehler' where id=?",(i,))
                continue
            with gxstore.write(db):
                db.execute('update tasks set '+field+'=? where id=?',(value,i))
                flow.done(db,field+':'+str(i))
        if not db.execute('select 1 from tasks where '+where+' limit 1').fetchone():
            with gxstore.write(db):flow.phase(db,n+1)
    elif n==7:
        q=new('jsonl')
        with q.open('x',encoding='utf8') as f:
            for row in db.execute('select * from tasks'):print(json.dumps(row,ensure_ascii=False),file=f)
            for row in db.execute('select * from issues'):print(json.dumps(row,ensure_ascii=False),file=f)
        audit=publish('05_Qualitaetskontrolle','Inventar_'+J.name+'.jsonl',name(q))
        report=flow.status(db);report.pop('weiter')
        report.update(labels=dict(db.execute('select decision,count(*) from tasks group by decision')),inventar=audit,hinweis='Offene Fälle bleiben ungeklärt. ASR ist kein sicherer Sprachnachweis. E englisch, N ausgeschlossen, U unklar.')
        result=publish('04_Protokolle','Abschlussbericht_'+J.name+'.json',text=json.dumps(report,ensure_ascii=False,indent=2))
        with gxstore.write(db):
            flow.put(db,'report',result['destination']);flow.phase(db,8)
    return flow.status(db)
add(listen,'Nächste unklassifizierte WAVs und lokale Parakeet-Belege. Offenen Batch wieder anzeigen.','','',dict(count=dict(type='integer')))
add(decide,'Batch-ID aus listen. labels ist eine Zeichenfolge aus E/U/N je Zeile, reasons Liste mit je einer kurzen inhaltlichen Begründung aus Sprachbeleg und Kontext.','labels','batch labels reasons',dict(batch=dict(type='integer'),reasons=dict(type='array',items=dict(type='string'))))
add(stage,'Bearbeite die aktuelle Folgephase und speichere den Stand.','', '')


def visible():
    n=flow.level(db)
    if n<3:return [t for t in tools if t['name'] not in ('listen','decide','stage')]
    allow=('listen','decide','progress') if n==3 else ('stage','progress')
    return [t for t in tools if t['name'] in allow]
def main():
    sys.stdout.reconfigure(encoding='utf8')
    sys.stdin.reconfigure(encoding='utf8')
    for line in sys.stdin:
        m=json.loads(line)
        if 'id' not in m:continue
        method=m.get('method');args=m.get('params',{})
        response=dict(jsonrpc='2.0',id=m['id'])
        if method=='initialize':response['result']=dict(protocolVersion=args['protocolVersion'],capabilities=dict(tools={}),serverInfo=dict(name='gx',version='1.0'))
        elif method=='tools/list':response['result']=dict(tools=visible())
        elif method=='ping':response['result']={}
        elif method=='tools/call':
            log(call=args)
            try:
                stop=os.getenv('GX_DB_STOP')
                if stop and Path(stop).exists():raise gxstore.Blocked('GX_DB_STOP')
                with gxstore.write(db):pass
                value=dispatch(args['name'].removeprefix('gx_'),args.get('arguments') or {})
                if flow.level(db)<3 and args['name'] in ('pending','pair_batch','pairs','pair_index'):
                    flow.sync(db,J)
                text=json.dumps(value,ensure_ascii=False) if not isinstance(value,str) else value
                err=False
            except Exception as e:
                if db.in_transaction:db.rollback()
                if isinstance(e,sqlite3.OperationalError) and gxstore.busy(e):gxstore.signal('GX_DB_STOP: '+str(e))
                text=type(e).__name__+' '+str(e);err=True
            limit=6000 if args['name'] in ('listen','gx_listen') else 32000 if args['name'].endswith('manual') else 1850
            if len(text)>limit and not err:
                ref=new('txt')
                with ref.open('x',encoding='utf8') as f:f.write(text)
                text='Vollständig in '+name(ref)+' (gx_read oder gx_helper). Vorschau: '+text[:1500]
            log(error=err,result=text[:limit])
            response['result']=dict(content=[dict(type='text',text=text[:limit] or '(leer)')],isError=err)
        else:response['error']=dict(code=-32601,message='Unsupported method')
        print(json.dumps(response),flush=True)
if __name__=='__main__':main()
