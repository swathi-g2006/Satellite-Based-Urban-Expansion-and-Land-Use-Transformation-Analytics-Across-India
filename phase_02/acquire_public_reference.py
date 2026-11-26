"""Resume verified ranges of the public 2015 Geo-Wiki CSV, then filter city labels."""
import sys,json,hashlib,urllib.request,urllib.parse,csv,io,threading,time,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'phase_03'));from verified_download import get_range
BASE=R/'phase_02/reference_cache/geowiki_2015';BASE.mkdir(parents=True,exist_ok=True)
record=json.loads((R/'phase_02/reference_record_14871660.json').read_text());source=record['files'][0];URL=source['links']['self'];TOTAL=source['size'];EXPECTED=source['checksum'].split(':')[-1];SIZE=4*1024*1024
if shutil.disk_usage(BASE).free<TOTAL+300_000_000:raise SystemExit('Insufficient disk space for verified reference cache')
lock=threading.Lock();journal=BASE/'transfer.json';state=json.loads(journal.read_text()) if journal.exists() else {'source_record':14871660,'expected_bytes':TOTAL,'expected_md5':EXPECTED,'chunks':{},'complete':False}
if state['expected_bytes']!=TOTAL or state['expected_md5']!=EXPECTED:raise ValueError('Reference source version changed')
def save():
 tmp=journal.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2));tmp.replace(journal)
def fetch(index):
 start=index*SIZE;end=min(start+SIZE,TOTAL)-1;p=BASE/f'{index:05d}.chunk';key=str(index)
 if p.exists() and p.stat().st_size==end-start+1 and hashlib.sha256(p.read_bytes()).hexdigest()==state['chunks'].get(key):return
 data,total,etag=get_range(URL,start,end)
 if total!=TOTAL:raise ValueError('Reference length differs from published metadata')
 tmp=p.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(p)
 with lock:
  state['chunks'][key]=hashlib.sha256(data).hexdigest();save()
  if len(state['chunks'])%20==0:print('REFERENCE VERIFIED',len(state['chunks']),'/',(TOTAL+SIZE-1)//SIZE,'chunks',flush=True)
with ThreadPoolExecutor(max_workers=4) as pool:
 futures=[pool.submit(fetch,i) for i in range((TOTAL+SIZE-1)//SIZE)]
 for future in as_completed(futures):future.result()
paths=[BASE/f'{i:05d}.chunk' for i in range((TOTAL+SIZE-1)//SIZE)];md5=hashlib.md5()
for p in paths:md5.update(p.read_bytes())
if md5.hexdigest()!=EXPECTED:raise ValueError('Published source MD5 mismatch')
state['complete']=True;save();print('Published 2015 reference checksum verified',flush=True)
class Concat(io.RawIOBase):
 def __init__(self,paths):super().__init__();self.paths=iter(paths);self.src=next(self.paths).open('rb');self.eof=False
 def readable(self):return True
 def readinto(self,b):
  if self.eof:return 0
  total=0
  while total<len(b):
   n=self.src.readinto(memoryview(b)[total:]);total+=n
   if n:continue
   self.src.close()
   try:self.src=next(self.paths).open('rb')
   except StopIteration:self.eof=True;break
  return total
 def close(self):self.src.close();super().close()
boxes={'bengaluru':(77.3,12.7,77.9,13.3)}
for feature in json.loads((R/'phase_02/expansion_study_aois_v1.geojson').read_text())['features']:
 coords=feature['geometry']['coordinates'][0];boxes[feature['properties']['city'].lower()]=(min(p[0] for p in coords),min(p[1] for p in coords),max(p[0] for p in coords),max(p[1] for p in coords))
rows={city:[] for city in boxes};scanned=0
with io.TextIOWrapper(io.BufferedReader(Concat(paths)),encoding='utf-8-sig',newline='') as stream:
 for row in csv.DictReader(stream):
  scanned+=1
  try:x=float(row['center_x']);y=float(row['center_y'])
  except (KeyError,ValueError,TypeError):continue
  for city,(w,s,e,n) in boxes.items():
   if w<=x<=e and s<=y<=n:rows[city].append(row)
  if scanned%2_000_000==0:print('REFERENCE SCANNED',scanned,flush=True)
summary={'source':'https://zenodo.org/records/14871660','source_md5':EXPECTED,'license':record['metadata'].get('license'),'source_bytes_verified':TOTAL,'source_rows_scanned':scanned,'reference_year':2015,'cities':{},'acceptance':'Unreviewed source candidates; annotation timestamp is not imagery acquisition date. Local class coverage, clustered sampling, 10m-to-30m footprints and seasonal evidence must be assessed. No training labels automatically accepted.'}
for city,data in rows.items():
 dest=BASE/(city+'_2015_candidates.csv')
 with dest.open('w',newline='',encoding='utf-8') as f:
  writer=csv.DictWriter(f,fieldnames=['source_row_id']+[k for k in (data[0].keys() if data else ['validation_id','submission_item_id','sampleid','timestamp','class_id','class_name','reference_year','center_x','center_y']) if k]);writer.writeheader()
  for row in data:writer.writerow({'source_row_id':row.get('',''),**{k:v for k,v in row.items() if k}})
 from collections import Counter
 summary['cities'][city]={'points':len(data),'clusters':len({r['sampleid'] for r in data}),'class_counts':dict(Counter(r['class_name'] for r in data)),'file':str(dest.relative_to(R))}
(R/'phase_02/public_reference_extraction.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2),flush=True)
