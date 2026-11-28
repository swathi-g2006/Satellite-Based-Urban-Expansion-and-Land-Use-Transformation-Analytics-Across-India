"""Bounded provisional delivery: preserve three-date support and expose incomplete coverage."""
from common import *
import argparse,subprocess,os
from concurrent.futures import ThreadPoolExecutor,as_completed
from threading import Lock
import acquire as ac

def candidate_masks(c,year,items):
 base=ROOT/f'demo/expansion/{c["city_id"]}';p=profile(c);g=c['grid'];tr=from_origin(g['bounds'][0],g['bounds'][3],(g['bounds'][2]-g['bounds'][0])/512,(g['bounds'][3]-g['bounds'][1])/512)
 shapes=[transform_geom('EPSG:4326',g['crs'],f['geometry']) for f in read(ROOT/c['aoi_file'])['features']];ins=geometry_mask(shapes,(512,512),tr,invert=True);masks={}
 for f in items:
  q=base/f'qa/{f["id"]}.tif'
  if q.exists():
   try:
    with rasterio.open(q) as s:masks[f['id']]=ac.good(s.read(),f)&ins
   except Exception:pass
 # Screen a bounded pool of broad, low-cloud scenes if lookahead caches are incomplete.
 def rank(f):
  shape=transform_geom('EPSG:4326',g['crs'],f['geometry']);foot=geometry_mask([shape],(512,512),tr,invert=True)&ins
  return int(foot.sum())*(1-min(100,f['properties'].get('eo:cloud_cover',100))/100)
 ranked=sorted(items,key=rank,reverse=True)
 for f in ranked:
  if len(masks)>=12 and len({x['properties']['datetime'][:10] for x in items if x['id'] in masks})>=4:break
  if f['id'] in masks:continue
  q=base/f'qa/{f["id"]}.tif';crop(f,'landsat-c2-l2',ac.keys(f)[-3:],g['bounds'],(512,512),g['crs'],q)
  with rasterio.open(q) as s:masks[f['id']]=ac.good(s.read(),f)&ins
 return masks,ins

def prepare(city,budget):
 c=config(city);base=ROOT/f'demo/expansion/{city}'
 for year in YEARS:
  prov=base/f'imagery/{year}/provenance.json'
  if prov.exists() and all((prov.parent/n).exists() and digest(prov.parent/n)==h for n,h in read(prov)['output_sha256'].items()):
   print('RAPID REUSE COMPOSITE',city,year,flush=True);continue
  items=list({f['id']:f for f in catalog(city,year) if ac.platform(f) in (['LANDSAT_5','LANDSAT_7'] if year==2010 else ['LANDSAT_8','LANDSAT_9']) and f['id'].endswith('T1')}.values())
  selected=[f for f in items if (base/f'staged/{f["id"]}.tif').exists()]
  # Completed scenes are all retained; only new scene transfers are bounded.
  if len({f['properties']['datetime'][:10] for f in selected})<3:
   masks,ins=candidate_masks(c,year,items);daily={}
   for f in selected:
    if f['id'] in masks:
     day=f['properties']['datetime'][:10];daily[day]=daily.get(day,np.zeros(ins.shape,bool))|masks[f['id']]
   added=0
   while added<budget:
    counts=np.stack(list(daily.values())).sum(axis=0) if daily else np.zeros(ins.shape,'int32');scores=[]
    for f in items:
     if f in selected or f['id'] not in masks:continue
     day=f['properties']['datetime'][:10];new=masks[f['id']]&~daily.get(day,np.zeros(ins.shape,bool));scores.append((float((np.maximum(3-counts,0)*new).sum()),f))
    if not scores:break
    score,f=max(scores,key=lambda pair:pair[0])
    if score<=0:break
    selected.append(f);added+=1;day=f['properties']['datetime'][:10];daily[day]=daily.get(day,np.zeros(ins.shape,bool))|masks[f['id']]
    support=np.stack(list(daily.values())).sum(axis=0);coverage=100*int(((support>=3)&ins).sum())/int(ins.sum())
    if coverage>=90 and len(daily)>=3:break
  if len({f['properties']['datetime'][:10] for f in selected})<3:raise ValueError(f'{city} {year}: fewer than three verified acquisition dates available')
  save(base/f'selections/{year}.json',{'selected':selected,'rapid_demo':True,'new_scene_budget':budget,'full_selected_season':False,'selection':'Retain completed scenes; otherwise greedy QA coverage with bounded new scene transfers; three independent dates required per valid pixel'})
  result=ac.composite(c,year,selected);result.update(rapid_demo=True,full_selected_season=False,completion_scope='Provisional output generation only; incomplete spatial/seasonal support explicitly retained',rapid_selection_note='Available verified scene subset; at most eight new scenes per missing epoch; no missing pixel filling');save(prov,result)
  print('RAPID COMPOSITE COMPLETE',city,year,round(result['coverage_pct'],2),flush=True)
 ac.acquire_proxy(city)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--new-scenes',type=int,default=8);parser.add_argument('--transport',choices=['api','direct'],default='api');args=parser.parse_args();folder=Path(__file__).parent;lock=Lock();state={'pid':os.getpid(),'status':'running','scope':'Bengaluru complete; bounded provisional completion for Delhi and Mumbai','mode':'rapid_verified_subset','cities':{},'completed':[],'errors':{},'independent_validation':False}
 save(folder/'rapid_policy.json',{'transport':args.transport,'new_scenes_per_missing_epoch':args.new_scenes,'retain_all_completed_scenes':True,'minimum_independent_dates_per_valid_pixel':3,'coverage_gate_pct':90,'coverage_failures_are_not_passes':True,'missing_pixels_filled':False,'full_season_acceptance':False})
 # Avoid dropping observations that have already been fully downloaded.
 ac.prune=lambda c,y,selected:selected
 ac.PREFER_DIRECT_COG=args.transport=='direct'
 def work(city):
  with lock:state['cities'][city]='rapid_acquisition';save(folder/'progress.json',state)
  prepare(city,args.new_scenes)
  for script in ['model_changes.py','verify.py']:
   with lock:state['cities'][city]=script;save(folder/'progress.json',state)
   with (folder/f'{city}-rapid-output.log').open('a',encoding='utf-8') as log:subprocess.run([sys.executable,str(folder/script),'--city',city],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
  return city
 with ThreadPoolExecutor(max_workers=2) as pool:
  tasks={pool.submit(work,c):c for c in ['delhi','mumbai']}
  for future in as_completed(tasks):
   city=tasks[future]
   try:
    future.result()
    with lock:state['completed'].append(city);state['cities'][city]='provisional_outputs_verified';save(folder/'progress.json',state)
    print('RAPID CITY COMPLETE',city,flush=True)
   except Exception as exc:
    with lock:state['errors'][city]=str(exc);state['cities'][city]='failed_checkpoint_retained';save(folder/'progress.json',state)
    print('RAPID CITY ERROR',city,type(exc).__name__,str(exc),flush=True)
 if state['errors']:raise SystemExit(1)
 subprocess.run([sys.executable,str(folder/'finish.py')],cwd=ROOT,check=True)
 state['status']='three_city_provisional_delivery_complete';save(folder/'progress.json',state);print('THREE_CITY_PROVISIONAL_DELIVERY_COMPLETE',flush=True)
if __name__=='__main__':main()
