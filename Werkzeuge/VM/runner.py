import os,sys,resource,subprocess,base64,json
os.chdir('/work')
os.chown('.',1000,1000)
os.chmod('.',0o700)
os.chmod('/tmp',0o755)
os.setgroups([])
os.setgid(1000)
os.setuid(1000)
resource.setrlimit(resource.RLIMIT_NPROC,(40,40))
resource.setrlimit(resource.RLIMIT_NOFILE,(256,256))
resource.setrlimit(resource.RLIMIT_FSIZE,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(110,115))
os.umask(0o077)
os.environ.update(GX_INPUT='/input',GX_WORK='/work',LANG='C.UTF-8',DOTNET_SYSTEM_GLOBALIZATION_INVARIANT='1')
cmd=['python3','-B','/input/task.py'] if os.path.exists('/input/task.py') else ['/ps/pwsh','-NoLogo','-NoProfile','-NonInteractive','-File','/input/task.ps1']
with open('console.txt','wb') as f:rc=subprocess.call(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=f)
p='result.txt' if rc==0 and os.path.isfile('result.txt') else 'console.txt'
with open(p,'rb') as f:data=f.read(4194305)
if len(data)>4194304:rc=99;data=b'Output >4 MiB'
print('GXRESULT',rc,flush=True)
for i in range(0,len(data),3000):print(base64.b64encode(data[i:i+3000]).decode())
print('GXEND',flush=True)
