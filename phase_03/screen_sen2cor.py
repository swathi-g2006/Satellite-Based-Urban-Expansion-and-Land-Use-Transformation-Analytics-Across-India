import sys,json,urllib.request,urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'.runtime/geospatial'));sys.path.insert(0,str(R))
import rasterio,numpy as np
from rasterio.vrt import WarpedVRT
from stage_imagery import target
cache={}
def stage(f):
 folder=R/'sen2cor_staged'/f['id'];folder.mkdir(parents=True,exist_ok=True);arrays={}
 for key in ['SCL','AOT']:
  dest=folder/(key+'.tif');u=f['assets'][key]['href'];parts=urllib.parse.urlsplit(u);host=parts.hostname.split('.')[0];container=parts.path.split('/')[1]
  if not dest.exists():
   # Cache tokens per storage account; no per-asset signing request.
   tk=(host,container)
   if tk not in cache:cache[tk]=json.load(urllib.request.urlopen(f'https://planetarycomputer.microsoft.com/api/sas/v1/token/{host}/{container}',timeout=45))['token']
   with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MAX_RETRY='3'):
    with rasterio.open(u+'?'+cache[tk]) as src,WarpedVRT(src,**target,nodata=0) as v:a=v.read(1)
   temp=dest.with_suffix('.tmp.tif')
   with rasterio.open(temp,'w',driver='GTiff',**target,count=1,dtype=a.dtype,nodata=0,compress='deflate') as dst:dst.write(a,1)
   temp.replace(dest)
  with rasterio.open(dest) as src:arrays[key]=src.read(1)
 print('SEN2COR QA',f['id'],flush=True)
 return f['properties']['datetime'][:10],arrays
report=[]
for year in [2025,2026]:
 features=json.loads((R/f'sen2cor_{year}.json').read_text())['features'];daily={}
 with rasterio.open(R/f'outputs/{year}/valid_observation_count.tif') as src:inside=src.read(1)!=65535
 with ThreadPoolExecutor(max_workers=3) as pool:
  for date,a in pool.map(stage,features):
   valid=np.isin(a['SCL'],[4,5,6]);aot=a['AOT']*.001
   if date not in daily:daily[date]={t:np.zeros(inside.shape,bool) for t in [.15,.3,.5]}
   for t in [.15,.3,.5]:daily[date][t]|=valid&(a['AOT']>0)&(aot<=t)
 item={'year':year,'items':len(features),'dates':len(daily),'sensitivity_coverage_pct':{str(t):float(100*((np.stack([v[t] for v in daily.values()]).sum(axis=0)>=3)&inside).sum()/inside.sum()) for t in [.15,.3,.5]},'policy':'Exploratory AOT thresholds, not validated equivalents of Landsat aerosol categories; scale assumption 0.001 requires source metadata verification before acceptance.'};report.append(item);print(json.dumps(item),flush=True)
 (R/'sen2cor_quality_screen.json').write_text(json.dumps(report,indent=2)+'\n')
