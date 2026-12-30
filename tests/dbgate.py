from pathlib import Path
import sys,threading,http.server,http.client,tempfile
sys.path.insert(0,str(Path.cwd()/'Agent'))
import context_manager as c
stop=next(Path('Projekte').glob('DB-Test-*/werkzeugstand/stop'))
g=http.server.ThreadingHTTPServer(('127.0.0.1',0),c.Gate)
g.stop=stop;g.token='test'
threading.Thread(target=g.serve_forever,daemon=True).start()
h=http.client.HTTPConnection('127.0.0.1',g.server_port)
h.request('POST','/v1/chat/completions','{}',{'Authorization':'Bearer test'})
assert h.getresponse().status==400 and g.fault=='GX_DB_STOP'
print('Gate OK')
g.shutdown();g.server_close()
