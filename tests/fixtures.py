import uuid,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
g=root/'Projekte/Pruefdaten'
g.mkdir(parents=True,exist_ok=True)
j=root/'Ergebnisse'/uuid.uuid4().hex
j.mkdir()
os.environ.update(GX_JOB=str(j),GX_GAME=str(g))
from pathlib import Path
import sys,struct,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Werkzeuge'))
import gx
if (g/'io.utoc').exists():
 print(gx.read(gx.archive('game/io.utoc','list')['file']))
 raw=gx.archive('game/io.utoc','get','010000000000000000000002','ubulk')
 w=gx.embedded(raw['file'])
 assert gx.sha(gx.path(w['file']))==gx.sha(gx.path('game/probe.wav'))
 print('IOSTORE_OK',w)
def i(n):return struct.pack('<i',n)
def string(s):
    b=(s+'\0').encode('utf-16le')
    return i(-len(b)//2)+b
for v in range(4):
    txt=string('Grüße')
    h=i(0) if v>=2 else b''
    block=(i(1) if v>=2 else b'')+i(1)+h+string('Voice')+i(1)+h+string('Test_01')+i(12)+(i(0) if v else txt)
    if v:
        block=struct.pack('<4IBq',0x7574140e,0xfc034a67,0x9d90154a,0x1b7f37c3,v,25+len(block))+block+i(1)+txt+h
    p=gx.G/('Test'+str(v)+'.locres')
    if not p.exists():p.write_bytes(block)
    a=gx.locres('game/'+p.name)
    assert json.loads(gx.read(a['file']))['text']=='Grüße'
    print('locres',v,'OK')
