import json,subprocess as sp,sys,os,wave
from pathlib import Path
import uuid
j=Path.cwd()/'Ergebnisse'/uuid.uuid4().hex
j.mkdir()
os.environ.update(GX_JOB=str(j),GX_GAME=str(Path.cwd()/'Projekte/Pruefdaten'))
p=sp.Popen([sys.executable,'-I','-B','Werkzeuge/gx.py'],stdin=sp.PIPE,stdout=sp.PIPE,text=True,encoding='utf8')
def call(n,fail=False,**kw):
 print(json.dumps(dict(id=1,jsonrpc='2.0',method='tools/call',params=dict(name=n,arguments=kw))),file=p.stdin,flush=True)
 a=json.loads(p.stdout.readline())['result'];s=a['content'][0]['text'];print(n,s[:340]);assert a['isError']==fail
 return s

j=Path(os.environ['GX_JOB'])
(j/'first.txt').write_text('\n'.join(str(i) for i in range(900)),encoding='utf8')
(j/'second.txt').write_text('{"a": 400}',encoding='utf8')
(j/'idx.txt').write_text('x 000000000000000100000001 ExportBundleData 10 ../Dir/A.uasset\nx 000000000000000100000002 BulkData 11 ../Dir/A.ubulk\nx 000000000000000200000002 BulkData 12 ../Dir/A.ubulk\n',encoding='utf8')
doc=call('manual')
assert 'gx_pair_index' in doc and 'gx_publish' in doc and 'gx_transcribe' in doc and 'gx_helper' in doc
print(len(doc))
r=json.loads(call('pair_index',source='out/idx.txt'));assert r['pairs']==1 and r['unclear']==1
code="""import re,csv,json,socket,resource
def join_data(rows):
    d={}
    for s in rows[400:800]:
        if re.fullmatch('[0-9]+',s):d[int(s)]=s
    return sorted(set(d))
assert len(join_data(lines))==400 and len(lines[400:])==500
assert json.loads(inputs[1].read_text())['a']==join_data(lines)[0]
assert os.getuid()==1000 and not os.path.exists('/mnt/h')
for q in ['/input/0','/etc/test','/input/new']:
    try:open(q,'w')
    except OSError:pass
    else:raise Exception('write')
assert [x[1] for x in socket.if_nameindex()]==['lo']
try:socket.create_connection(('192.0.2.1',443),timeout=1)
except OSError:pass
else:raise Exception('network')
with open('result.txt','w') as f:csv.writer(f).writerow(['OK',len(join_data(lines))])
"""
v=json.loads(call('helper',language='python',source='out/first.txt',inputs=['out/second.txt'],script=code))
assert 'OK,400' in v['preview']
v=json.loads(call('helper',language='powershell',source='out/first.txt',script="""function Count-Rows($r) { ($r[400..799] | Group-Object).Count }
$data=Get-Content $inputs[0]
if ((Count-Rows $data) -eq 400) { 'OK400' }
if (Test-Path '/mnt/host') {throw 'Host'}
"""))
assert 'OK400' in v['preview']
p.stdin.close();p.wait();print('PASSED')
