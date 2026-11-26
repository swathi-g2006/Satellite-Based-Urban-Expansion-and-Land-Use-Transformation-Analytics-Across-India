"""Resume supplemental seasonal scenes and rebuild affected epoch composites."""
import sys,json,urllib.request,urllib.parse,time,os,atexit,traceback,uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
import stage_imagery as st
from preprocess import run
candidates=json.loads((R/'additional_scene_candidates.json').read_text())
# Hold a Windows OS lock for the entire run. It is released even if killed.
import msvcrt
lock_file=(R/'supplemental.lock').open('a+b')
lock_file.seek(0);lock_file.write(b'0');lock_file.flush();lock_file.seek(0)
try:msvcrt.locking(lock_file.fileno(),msvcrt.LK_NBLCK,1)
except OSError:raise SystemExit('Another supplemental run is active. Wait for it to finish.')
atexit.register(lock_file.close)
state={'completed':[],'errors':[],'status':'running','pid':os.getpid()}
(R/'supplemental_progress.json').write_text(json.dumps(state,indent=2)+'\n')
def process(pair):
 year,s=pair
 # Candidate metadata carries the original public asset links.
 st.sources[s['id']]={'assets':{k:{'href':v} for k,v in s['assets'].items()}}
 e={'year':year,'id':s['id'],'date':s['datetime'][:10],'platform':s['platform']}
 for key in ['qa_pixel','qa_radsat']:
  p=R.parent/'phase_02/qa_cache'/(s['id']+'_'+key+'.tif')
  if not p.exists():
   public=s['assets'][key].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
   for attempt in range(4):
    try:
     signed=json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?'+urllib.parse.urlencode({'href':public}),timeout=45))['href']
     with urllib.request.urlopen(signed,timeout=120) as response:data=response.read(30000001)
     if len(data)>30000000 or data[:4] not in [b'II*\x00',b'MM\x00*',b'II+\x00',b'MM\x00+']:raise ValueError('Invalid QA TIFF')
     tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp');tmp.write_bytes(data);tmp.replace(p);break
    except Exception:
     if attempt==3:raise
     time.sleep(2**attempt)
  e[key+'_file']=str(p.relative_to(R.parent))
 return year,st.stage(e)
tasks=[(int(y),s) for y,rows in candidates.items() for s in rows]
with ThreadPoolExecutor(max_workers=2) as pool:
 futures={pool.submit(process,p):p for p in tasks}
 for f in as_completed(futures):
  y,s=futures[f]
  try:
   year,scene=f.result();dest=R/f'manifest_{year}.json';m=json.loads(dest.read_text());m['scenes']=[x for x in m['scenes'] if x['source_id']!=scene['source_id']]+[scene];tmp=dest.with_suffix('.tmp.json');tmp.write_text(json.dumps(m,indent=2)+'\n');tmp.replace(dest)
   state['completed'].append(s['id']);print('SUPPLEMENTAL COMPLETE',s['id'],flush=True)
  except Exception as exc:
   traceback.print_exc()
   state['errors'].append({'id':s['id'],'error_type':type(exc).__name__,'filename':str(getattr(exc,'filename',None)),'winerror':getattr(exc,'winerror',None)});print('SUPPLEMENTAL FAILED',s['id'],type(exc).__name__,flush=True)
  (R/'supplemental_progress.json').write_text(json.dumps(state,indent=2)+'\n')
state['status']='downloads_failed' if state['errors'] else 'compositing'
(R/'supplemental_progress.json').write_text(json.dumps(state,indent=2)+'\n')
if state['errors']:raise SystemExit('Resolve failed supplemental scenes before compositing.')
for year in [2015,2025,2026]:run(R/f'manifest_{year}.json',R/'outputs'/str(year))

state['status']='processing_finished_pending_quality_review'
(R/'supplemental_progress.json').write_text(json.dumps(state,indent=2)+'\n')
