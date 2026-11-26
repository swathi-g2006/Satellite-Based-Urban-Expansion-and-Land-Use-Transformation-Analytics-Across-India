import sys,threading,tempfile,hashlib,contextlib,io,re
from pathlib import Path
sys.path.insert(0,'phase_03');import verified_download as vd
sys.path.insert(0,'.runtime/geospatial');import rasterio,numpy as np
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
with tempfile.TemporaryDirectory(dir='qa') as td:
 root=Path(td);source=root/'source.tif'
 with rasterio.open(source,'w',driver='GTiff',width=256,height=256,count=1,dtype='uint16') as s:s.write(np.random.default_rng(42).integers(0,65535,(256,256),dtype='uint16'),1)
 raw=source.read_bytes();state={'cut':False,'ranges':[]}
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_GET(self):
   start,end=map(int,re.fullmatch(r'bytes=(\d+)-(\d+)',self.headers['Range']).groups());state['ranges'].append((start,end));data=raw[start:end+1];self.send_response(206);self.send_header('Content-Range',f'bytes {start}-{end}/{len(raw)}');self.send_header('Content-Length',str(len(data)));self.send_header('ETag','"stable-test-source"');self.end_headers()
   if len(data)>1 and not state['cut']:state['cut']=True;self.wfile.write(data[:len(data)//2]);self.close_connection=True
   else:self.wfile.write(data)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/source';vd.CHUNK=32768
 try:
  with contextlib.redirect_stdout(io.StringIO()):dest=vd.download(url,root/'verified.tif','test-source')
  assert hashlib.sha256(dest.read_bytes()).digest()==hashlib.sha256(raw).digest()
  import json
  journal=dest.with_suffix('.tif.transfer.json');record=json.loads(journal.read_text());record.pop('sha256');record['complete']=False;keep=record['chunks'][:2];record['chunks']=keep;journal.write_text(json.dumps(record));partial=dest.with_suffix('.tif.part');partial.write_bytes(raw[:sum(c['length'] for c in keep)]+b'incomplete trailing bytes');dest.unlink();state['ranges']=[]
  with contextlib.redirect_stdout(io.StringIO()):vd.download(url,dest,'test-source')
  assert dest.read_bytes()==raw
  assert state['ranges'][1][0]==65536,state['ranges']
  print('PASS: truncated response recovered; exact bytes verified; interrupted transfer resumed at byte 65536 after validating cached chunks.')
 finally:server.shutdown();server.server_close()
