"""Resumable, ETag-pinned HTTP range transfers with per-chunk SHA256 checks."""
import json,hashlib,re,time,urllib.request,urllib.error
from pathlib import Path
CHUNK=1024*1024
def get_range(url,start,end,etag=None):
 for attempt in range(8):
  try:
   headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity','Cache-Control':'no-cache'}
   if etag:headers['If-Match']=etag
   req=urllib.request.Request(url+('&' if '?' in url else '?')+'range_request='+str(time.time_ns()),headers=headers)
   with urllib.request.urlopen(req,timeout=90) as response:
    if response.status!=206:raise ValueError('Server did not honor byte range')
    m=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',response.headers.get('Content-Range',''))
    if not m or int(m[1])!=start or int(m[2])!=end:raise ValueError('Incorrect Content-Range')
    actual=response.headers.get('ETag');total=int(m[3])
    if etag and actual!=etag:raise ValueError('Source ETag changed')
    data=response.read(end-start+2)
    if len(data)!=end-start+1:raise ValueError('Truncated range')
    return data,total,actual
  except urllib.error.HTTPError as exc:
   if exc.code in [401,403,412]:raise
   if attempt==7:raise
  except Exception:
   if attempt==7:raise
  time.sleep(min(2**attempt,16))
def download(url,dest,identity):
 dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True)
 partial=dest.with_suffix(dest.suffix+'.part');journal=dest.with_suffix(dest.suffix+'.transfer.json')
 first,total,etag=get_range(url,0,0)
 if not etag:raise ValueError('Source must supply ETag for resume safety')
 state={'identity':identity,'etag':etag,'total':total,'chunks':[],'complete':False}
 if journal.exists():
  old=json.loads(journal.read_text())
  if any(old.get(k)!=state[k] for k in ['identity','etag','total']):raise ValueError('Source changed; inspect cached transfer before restarting')
  state=old
 if dest.exists() and state.get('complete'):
  if dest.stat().st_size==total and hashlib.sha256(dest.read_bytes()).hexdigest()==state.get('sha256'):return dest
  raise ValueError('Completed cached file failed integrity verification')
 offset=0
 if state['chunks']:
  with partial.open('rb') as src:
   for c in state['chunks']:
    data=src.read(c['length'])
    if len(data)!=c['length'] or hashlib.sha256(data).hexdigest()!=c['sha256']:raise ValueError('Partial cache failed chunk integrity check')
    offset+=len(data)
 with partial.open('r+b' if partial.exists() else 'w+b') as out:
  out.truncate(offset);out.seek(offset)
  while offset<total:
   end=min(offset+CHUNK,total)-1;data,size,current=get_range(url,offset,end,etag)
   if size!=total:raise ValueError('Source length changed')
   out.write(data);out.flush()
   state['chunks'].append({'offset':offset,'length':len(data),'sha256':hashlib.sha256(data).hexdigest()});offset+=len(data)
   tmp=journal.with_suffix('.tmp.json');tmp.write_text(json.dumps(state));tmp.replace(journal)
   print('VERIFIED BYTES',identity,offset,'/',total,flush=True)
 if partial.stat().st_size!=total:raise ValueError('Final length mismatch')
 import rasterio
 with rasterio.open(partial) as src:
  for _,window in src.block_windows(1):src.read(window=window)
 state.update(complete=True,sha256=hashlib.sha256(partial.read_bytes()).hexdigest())
 partial.replace(dest);journal.write_text(json.dumps(state,indent=2)+'\n');return dest
