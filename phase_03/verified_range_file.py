"""Seekable TIFF reader with verified persistent HTTP blocks for AOI-only access."""
import io,json,hashlib,os
from pathlib import Path
from verified_download import get_range
class VerifiedRangeFile(io.RawIOBase):
 def __init__(self,url,folder,identity,contiguous=None):
  super().__init__();self.url=url;self.folder=Path(folder);self.folder.mkdir(parents=True,exist_ok=True);self.identity=identity;self.pos=0;self.block_size=1024*1024
  _,self.total,self.etag=get_range(url,0,0)
  self.journal=self.folder/'blocks.json';self.state={'identity':identity,'etag':self.etag,'total':self.total,'blocks':{}}
  if self.journal.exists():
   old=json.loads(self.journal.read_text())
   if any(old[k]!=self.state[k] for k in ['identity','etag','total']):raise ValueError('Block cache source changed')
   self.state=old
  self.prefix=None;self.prefix_length=0
  if contiguous:
   p=Path(contiguous);j=p.with_suffix(p.suffix+'.transfer.json');part=p.with_suffix(p.suffix+'.part')
   if j.exists() and part.exists():
    d=json.loads(j.read_text())
    if d['etag']==self.etag and d['total']==self.total:
     with part.open('rb') as src:
      for c in d['chunks']:
       a=src.read(c['length'])
       if hashlib.sha256(a).hexdigest()!=c['sha256']:raise ValueError('Previous checkpoint corrupt')
       self.prefix_length+=len(a)
     self.prefix=part
 def readable(self):return True
 def seekable(self):return True
 def tell(self):return self.pos
 def seek(self,offset,whence=0):
  n=offset if whence==0 else self.pos+offset if whence==1 else self.total+offset
  if n<0:raise ValueError('Negative seek')
  self.pos=n;return n
 def readinto(self,b):
  data=self.read(len(b));b[:len(data)]=data;return len(data)
 def read(self,size=-1):
  end=self.total if size is None or size<0 else min(self.total,self.pos+size);out=[]
  while self.pos<end:
   if self.prefix and self.pos<self.prefix_length:
    count=min(end,self.prefix_length)-self.pos
    with self.prefix.open('rb') as src:src.seek(self.pos);data=src.read(count)
    out.append(data);self.pos+=len(data);continue
   index=self.pos//self.block_size;start=index*self.block_size;stop=min(start+self.block_size,self.total)-1;key=str(index);p=self.folder/(key+'.block')
   data=p.read_bytes() if p.exists() else None
   good=data is not None and len(data)==stop-start+1 and hashlib.sha256(data).hexdigest()==self.state['blocks'].get(key)
   if not good:
    data,total,etag=get_range(self.url,start,stop,self.etag)
    if total!=self.total:raise ValueError('Source size changed')
    tmp=p.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(p);self.state['blocks'][key]=hashlib.sha256(data).hexdigest();tmp=self.journal.with_suffix('.tmp');tmp.write_text(json.dumps(self.state));tmp.replace(self.journal)
   local=self.pos-start;chunk=data[local:min(len(data),end-start)];out.append(chunk);self.pos+=len(chunk)
  return b''.join(out)
