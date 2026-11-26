import sys,json,urllib.request,urllib.parse,hashlib,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
R=Path(__file__).resolve().parent; W=R.parent
sys.path.insert(0,str(W/'.runtime/geospatial'))
from pyproj import Geod
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
fc=json.loads((R/'expansion_candidate_aois.geojson').read_text())
for f in fc['features']:
 p=f['properties'];p.update(status='frozen_project_study_envelope',aoi_version='1.0',selection_authority='User instructed completion of Phase 2; project-defined envelope selected under implementation delegation',purpose='Fixed expansion study envelope for all five years; not a municipal jurisdiction')
 ring=f['geometry']['coordinates'][0];area,_=Geod(ellps='WGS84').polygon_area_perimeter([c[0] for c in ring],[c[1] for c in ring]);p['geodesic_envelope_area_km2']=abs(area)/1e6
save(R/'expansion_study_aois_v1.geojson',fc)
def inventory(task):
 f,year=task;city=f['properties']['city'];ring=f['geometry']['coordinates'][0];bbox=[min(p[0] for p in ring),min(p[1] for p in ring),max(p[0] for p in ring),max(p[1] for p in ring)]
 end=f'{year}-12-31' if year<2026 else '2026-11-22'
 params={'collections':'landsat-c2l2-sr','bbox':','.join(map(str,bbox)),'datetime':f'{year}-01-01T00:00:00Z/{end}T23:59:59Z','limit':500}
 initial='https://landsatlook.usgs.gov/stac-server/search?'+urllib.parse.urlencode(params);url=initial;items={};pages=0;seen=set()
 try:
  while url:
   if url in seen:raise ValueError('Repeated pagination URL')
   seen.add(url)
   for attempt in range(3):
    try:
     with urllib.request.urlopen(url,timeout=35) as response:data=json.load(response)
     break
    except Exception:
     if attempt==2:raise
     time.sleep(2)
   pages+=1;save(R/'expansion_catalog'/city/f'{year}_page_{pages}.json',data)
   for ftr in data.get('features',[]):items[ftr['id']]=ftr
   nexts=[x for x in data.get('links',[]) if x.get('rel')=='next'];url=urllib.parse.urljoin(url,nexts[0]['href']) if nexts else None
   if pages>=20 and url:raise ValueError('Pagination cap')
  season=[f for f in items.values() if int(f['properties']['datetime'][5:7])<=3 and f['properties'].get('landsat:collection_category')=='T1']
  preferred=['LANDSAT_5','LANDSAT_7'] if year==2010 else ['LANDSAT_8','LANDSAT_9']
  selected=[f for f in season if f['properties']['platform'] in preferred]
  save(R/'expansion_manifests'/city/f'scenes_{year}.json',list(items.values()))
  return {'city':city,'year':year,'status':'complete','bbox':bbox,'query_url':initial,'annual_records':len(items),'january_march_tier1_records':len(season),'preferred_season_records':len(selected),'platform_counts':dict(Counter(f['properties']['platform'] for f in selected)),'pixel_coverage':'not_assessed','extent_area_km2':f['properties']['geodesic_envelope_area_km2']}
 except Exception as exc:return {'city':city,'year':year,'status':'failed','error':str(exc),'query_url':initial}
tasks=[(f,y) for f in fc['features'] for y in [2010,2015,2020,2025,2026]]
with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(inventory,tasks))
save(R/'expansion_inventory.json',{'status':'complete' if all(x['status']=='complete' for x in results) else 'partial','aoi_file':'phase_02/expansion_study_aois_v1.geojson','aoi_sha256':hashlib.sha256((R/'expansion_study_aois_v1.geojson').read_bytes()).hexdigest(),'results':results})
for r in results:print(json.dumps({k:v for k,v in r.items() if k!='query_url'}),flush=True)
