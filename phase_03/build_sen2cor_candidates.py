"""Build explicit Sen2Cor candidates; does not grant scientific acceptance."""
import sys,json,urllib.request,urllib.parse,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent;W=R.parent;sys.path.insert(0,str(R));from preprocess import run
from stage_imagery import target,readable
from verified_download import download
from verified_range_file import VerifiedRangeFile
import rasterio,numpy as np
from rasterio.vrt import WarpedVRT
MAP={'blue':'B02','green':'B03','red':'B04','nir08':'B8A','swir16':'B11','swir22':'B12'}
tokens={}
def stage(f):
 folder=R/'sen2cor_staged'/f['id'];files={'qa_pixel':str((folder/'SCL.tif').relative_to(W)),'qa_radsat':str((folder/'SCL.tif').relative_to(W)),'atmospheric':str((folder/'AOT.tif').relative_to(W))}
 missing=[(name,key) for name,key in MAP.items() if not readable(folder/(name+'.tif'))]
 G=json.loads((W/'phase_02/pixel_coverage_results.json').read_text())['grid']
 for offset in range(0,len(missing),1):
  group=missing[offset:offset+1]
  params=[('collection','sentinel-2-l2a'),('item',f['id']),('coord_crs',G['crs']),('dst_crs',G['crs']),('nodata','0'),('return_mask','false'),('unscale','false'),('resampling','nearest'),('reproject','nearest')]+[('assets',key) for name,key in group]
  bounds=','.join(str(x) for x in G['bounds'])
  url=f"https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/{bounds}/{G['width']}x{G['height']}.tif?"+urllib.parse.urlencode(params)
  for attempt in range(5):
   try:
    with urllib.request.urlopen(urllib.request.Request(url+'&crop_retry='+str(time.time_ns()),headers={'Cache-Control':'no-cache'}),timeout=180) as response:
     data=response.read(50000001);expected=response.headers.get('Content-Length')
    if len(data)>50000000 or (expected and len(data)!=int(expected)):raise ValueError('Truncated or oversized server crop')
    with rasterio.MemoryFile(data) as memory:
     with memory.open() as src:
      if src.count!=len(group) or src.shape!=(G['height'],G['width']) or src.crs!=rasterio.crs.CRS.from_user_input(G['crs']) or src.transform!=target['transform']:raise ValueError('Subset grid or band mismatch')
      arrays=src.read()
    for i,(name,key) in enumerate(group):
     dest=folder/(name+'.tif');temp=dest.with_suffix('.tmp.tif')
     with rasterio.open(temp,'w',driver='GTiff',**target,count=1,dtype='uint16',nodata=0,compress='deflate') as dst:dst.write(arrays[i],1)
     if not readable(temp):raise ValueError('Crop failed full read')
     temp.replace(dest)
     import hashlib
     (folder/(name+'.integrity.json')).write_text(json.dumps({'source_item':f['id'],'source_asset':key,'method':'Official Planetary Computer server-side subset, unscaled nearest resampling to exact frozen grid','sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'source_response_bytes':len(data),'full_raster_read_pass':True},indent=2)+'\n')
     print('VERIFIED CROP',f['id'],name,flush=True)
    break
   except Exception as exc:
    print('CROP RETRY',f['id'],attempt+1,type(exc).__name__,str(exc) if isinstance(exc,ValueError) else '',flush=True)
    if attempt==4:raise
    time.sleep(min(2**attempt,16))
 for name in MAP:files[name]=str((folder/(name+'.tif')).relative_to(W))
 return {'date':f['properties']['datetime'][:10],'platform':'SENTINEL_2','source_id':f['id'],'files':files}
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--years',nargs='+',type=int,default=[2025,2026]);args=parser.parse_args()
for y in args.years:
 features=json.loads((R/f'sen2cor_{y}.json').read_text())['features']
 latest={}
 for feature in features:
  acquisition=feature['id'].rsplit('_',1)[0]
  if acquisition not in latest or feature['id']>latest[acquisition]['id']:latest[acquisition]=feature
 features=list(latest.values());daily={}
 with rasterio.open(R/f'outputs/{y}/valid_observation_count.tif') as src:inside=src.read(1)!=65535
 for f in features:
  folder=R/'sen2cor_staged'/f['id']
  with rasterio.open(folder/'SCL.tif') as src:scl=src.read(1)
  with rasterio.open(folder/'AOT.tif') as src:aot=src.read(1)
  v=np.isin(scl,[4,5,6])&(aot>0)&(aot<=300);d=f['properties']['datetime'][:10]
  if d not in daily:daily[d]=v
  else:daily[d]|=v
 n=np.zeros(inside.shape,'uint8');chosen=[];remaining=dict(daily)
 while remaining and (len(chosen)<6 or ((n>=3)&inside).sum()/inside.sum()<.995):
  date=max(remaining,key=lambda d:int((remaining[d]&(n<3)&inside).sum()));v=remaining.pop(date);n+=v;chosen.append(date)
  if len(chosen)>=10:break
 selected=[f for f in features if f['properties']['datetime'][:10] in chosen]
 print('SELECTED',y,len(chosen),'dates',len(selected),'items',flush=True)
 manifest=R/f'manifest_sen2cor_{y}.json'
 with ThreadPoolExecutor(max_workers=3) as pool:scenes=list(pool.map(stage,selected))
 manifest.write_text(json.dumps({'year':y,'scenes':scenes,'source':'Sentinel-2 Sen2Cor','aot_threshold':.3,'status':'candidate_requires_cross_sensor_validation','selection':'Greedy quality coverage; minimum six dates, maximum ten. Not a complete seasonal census.'},indent=2)+'\n')
 out=R/'outputs_sen2cor'/str(y);run(manifest,out)
 p=out/'provenance.json';meta=json.loads(p.read_text());meta.update(status='sen2cor_candidate_pending_validation',source='Sentinel-2 Level-2A Sen2Cor',aot_threshold=.3,scaling='(DN-1000)/10000; sample source metadata verified',resampling='Nearest neighbor to frozen 30m grid; not area aggregation',cross_sensor_harmonization='Not performed; do not use directly in historical change estimates',selection='Quality-selected subset of January-March dates');p.write_text(json.dumps(meta,indent=2)+'\n')

# RUN_POST_BUILD_REVIEW
import subprocess
subprocess.run([sys.executable,str(R/'review_sen2cor.py')],cwd=W,check=True)
review=json.loads((R/'sen2cor_cross_sensor_review.json').read_text())
summary={'phase':3,'status':'candidate_processing_finished_scientific_acceptance_pending','source':'Sentinel-2 Sen2Cor','epochs':review,'limitations':['AOT 0.30 policy is provisional; not a validated equivalence to Landsat aerosol flags','Seasonal median agreement is diagnostic and does not establish near-simultaneous calibration','Historical sensor consistency and independent reference readiness remain unresolved']}
(R/'sen2cor_pipeline_result.json').write_text(json.dumps(summary,indent=2)+'\n')
print('SENTINEL2_BUILD_AND_REVIEW_FINISHED',flush=True)
