"""Stage AOI-clipped public Landsat reflectance and atmospheric quality bands."""
import sys,json,urllib.request,urllib.parse,time,os,uuid,traceback
from pathlib import Path
R=Path(__file__).resolve().parent;W=R.parent
sys.path.insert(0,str(W/'.runtime/geospatial'))
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.enums import Resampling
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
grid=json.loads((W/'phase_02/pixel_coverage_results.json').read_text())['grid']
target=dict(crs=grid['crs'],transform=from_origin(grid['bounds'][0],grid['bounds'][3],30,30),width=grid['width'],height=grid['height'])
token=None;lock=Lock();records=[]
bands=['blue','green','red','nir08','swir16','swir22']
sources={}
for p in (W/'phase_02/catalog_responses').glob('*.json'):
 for f in json.loads(p.read_text()).get('features',[]):sources[f['id']]=f
selected=json.loads((W/'phase_02/qa_download_manifest.json').read_text())
def stage_one(entry,key,token_query):
 scene=sources[entry['id']];folder=R/'staged'/entry['id'];folder.mkdir(parents=True,exist_ok=True)
 atmos='atmos_opacity' if entry['platform'] in ['LANDSAT_5','LANDSAT_7'] else 'aerosol_qa'
 if atmos not in scene['assets']:
  atmos=next(k for k,v in scene['assets'].items() if 'SR_QA_AEROSOL' in v.get('href',''))
 name='atmospheric' if key==atmos else key;dest=folder/(name+'.tif')
 if dest.exists():return dest
 url=scene['assets'][key]['href'].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
 with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_CONNECTTIMEOUT='20',GDAL_HTTP_MAX_RETRY='2',GDAL_HTTP_RETRY_DELAY='2',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.TIF,.tif'):
  with rasterio.open(url+'?'+token_query) as src:
   dtype='int16' if key=='atmos_opacity' else ('uint8' if name=='atmospheric' else 'uint16')
   nodata=-9999 if key=='atmos_opacity' else (255 if name=='atmospheric' else 0)
   with WarpedVRT(src,**target,dtype=dtype,resampling=Resampling.nearest,nodata=nodata) as vrt:
    profile=dict(driver='GTiff',**target,count=1,dtype=dtype,nodata=nodata,compress='deflate',tiled=True)
    temp=dest.with_name(dest.stem+'.'+str(os.getpid())+'.'+uuid.uuid4().hex+'.tmp.tif')
    with rasterio.open(temp,'w',**profile) as dst:
     for _,window in dst.block_windows(1):dst.write(vrt.read(1,window=window),1,window=window)
    temp.replace(dest)
 return dest
def _stage(entry):
 global token
 scene=sources[entry['id']];files={};folder=R/'staged'/entry['id'];folder.mkdir(parents=True,exist_ok=True)
 atmos='atmos_opacity' if entry['platform'] in ['LANDSAT_5','LANDSAT_7'] else 'aerosol_qa'
 if atmos not in scene['assets']:
  matches=[k for k,v in scene['assets'].items() if 'SR_QA_AEROSOL' in v.get('href','')];atmos=matches[0] if matches else atmos
 for key in bands+[atmos]:
  name='atmospheric' if key==atmos else key;dest=folder/(name+'.tif')
  if not readable(dest):
   url=scene['assets'][key]['href'].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
   with lock:
    if token is None:
     signed=json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?'+urllib.parse.urlencode({'href':url}),timeout=30))['href'];token=urllib.parse.urlsplit(signed).query
   started=time.perf_counter()
   with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_CONNECTTIMEOUT='20',GDAL_HTTP_MAX_RETRY='2',GDAL_HTTP_RETRY_DELAY='2',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.TIF,.tif'):
    with rasterio.open(url+'?'+token) as src:
     dtype='int16' if key=='atmos_opacity' else ('uint8' if name=='atmospheric' else 'uint16')
     nodata=-9999 if key=='atmos_opacity' else (255 if name=='atmospheric' else 0)
     with WarpedVRT(src,**target,dtype=dtype,resampling=Resampling.nearest,nodata=nodata) as vrt:
      profile=dict(driver='GTiff',**target,count=1,dtype=dtype,nodata=nodata,compress='deflate',tiled=True)
      temp=dest.with_name(dest.stem+'.'+str(os.getpid())+'.'+uuid.uuid4().hex+'.tmp.tif')
      with rasterio.open(temp,'w',**profile) as dst:
       for _,window in dst.block_windows(1):dst.write(vrt.read(1,window=window),1,window=window)
      temp.replace(dest)
   with lock:print(entry['year'],entry['id'],name,round(time.perf_counter()-started,1),'seconds',flush=True)
  files[name]=str(dest.relative_to(W))
 files['qa_pixel']=entry['qa_pixel_file'];files['qa_radsat']=entry['qa_radsat_file']
 return dict(date=entry['date'],platform=entry['platform'],source_id=entry['id'],files=files)
def stage(entry):
 # Refresh signed access on retries, retain atomically completed band files.
 global token
 for attempt in range(1,5):
  try:return _stage(entry)
  except Exception as exc:
   with lock:token=None
   print('RETRY',entry['id'],'attempt',attempt,type(exc).__name__,'file',getattr(exc,'filename',None),'winerror',getattr(exc,'winerror',None),flush=True)
   if attempt==4:raise
   time.sleep(min(2**attempt,16))

def readable(path):
 try:
  with rasterio.open(path) as src:
   if src.width!=target['width'] or src.height!=target['height']:return False
   if src.crs!=rasterio.crs.CRS.from_user_input(target['crs']) or src.transform!=target['transform']:return False
   for _,window in src.block_windows(1):src.read(1,window=window)
  return True
 except Exception:return False

if __name__=='__main__':
 import argparse
 from concurrent.futures import as_completed
 p=argparse.ArgumentParser();p.add_argument('--limit',type=int);p.add_argument('--year',type=int);p.add_argument('--workers',type=int,default=2);a=p.parse_args()
 tasks=[e for e in selected if a.year is None or e['year']==a.year]
 if a.limit:tasks=tasks[:a.limit]
 results=[];errors=[]
 report_path=R/('staging_result_'+str(a.year)+'.json' if a.year else 'staging_result.json')
 def checkpoint():
  for year in sorted({e['year'] for e in tasks}):
   dest=R/f'manifest_{year}.json'
   tmp=dest.with_suffix('.tmp.json')
   tmp.write_text(json.dumps({'year':year,'scenes':[s for y,s in results if y==year]},indent=2)+'\n');tmp.replace(dest)
  report={'requested_scenes':len(tasks),'staged_scenes':len(results),'errors':errors,'complete':len(results)==len(tasks)}
  tmp=report_path.with_suffix('.tmp.json');tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(report_path)
 with ThreadPoolExecutor(max_workers=a.workers) as pool:
  futures={pool.submit(stage,e):e for e in tasks}
  for f in as_completed(futures):
   e=futures[f]
   try:results.append((e['year'],f.result()))
   except Exception as exc:
    errors.append({'id':e['id'],'error_type':type(exc).__name__})
    print('STAGING FAILED',e['id'],type(exc).__name__,'file',getattr(exc,'filename',None),'winerror',getattr(exc,'winerror',None),flush=True)
   checkpoint()
 checkpoint()
 raise SystemExit(0 if len(results)==len(tasks) else 1)
