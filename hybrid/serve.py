from pathlib import Path
import os,sys,logging
from dotenv import dotenv_values
from flask import send_from_directory,request,abort
root=Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0,str(root.parent))
key=dotenv_values(root.parent.parent/'outputs/kannakku/.env',interpolate=False).get('SARVAM_API_KEY')
if key:os.environ['SARVAM_API_KEY']=key
from app import app
import production
port=8734
@app.before_request
def local():
 if request.host!=f'localhost:{port}' or request.remote_addr!='127.0.0.1':abort(403)
@app.route('/studio/<path:name>')
def studio(name):return send_from_directory(root/'assets',name)
def landing():
 s=(root.parent/'static/index.html').read_text(encoding='utf8')
 return s.replace('</head>','<link rel="stylesheet" href="/studio/look.css"><script defer src="/studio/bridge.js"></script></head>').replace('<body data-mode="story">','<body data-mode="story">'+(root/'hero.txt').read_text(encoding='utf-8-sig')+'<div id="native" hidden>').replace('</body>','</div></body>')
app.view_functions['index']=landing
# Keep the full request guard and restrict the local origin to this one loopback server.
guard=(root.parent/'production.py').read_text(encoding='utf8').replace('!= "https://" + request.host','!= "http://localhost:8734"')
exec(compile(guard,'production.py','exec'),production.__dict__)
production.protect(app)
from functools import lru_cache
import gzip
@lru_cache(maxsize=24)
def packed(path,etag):
 return gzip.compress(Path(path).read_bytes(), compresslevel=4)
@app.after_request
def compress(response):
 if response.status_code==200 and request.path.endswith(('.js','.css')) and 'gzip' in request.accept_encodings and response.direct_passthrough:
  path=getattr(getattr(response.response,'file',None),'name',None)
  if path:
   response.close()
   response.direct_passthrough=False
   response.set_data(packed(path,response.get_etag()[0]))
   response.headers['Content-Encoding']='gzip'
   response.vary.add('Accept-Encoding')
   response.set_etag(response.get_etag()[0]+'-gzip')
 return response
logging.getLogger("werkzeug").disabled=True
print('Local preview ready. Speech configured:',bool(os.environ.get('SARVAM_API_KEY')),flush=True)
app.run(host='127.0.0.1',port=port,debug=False,use_reloader=False)



