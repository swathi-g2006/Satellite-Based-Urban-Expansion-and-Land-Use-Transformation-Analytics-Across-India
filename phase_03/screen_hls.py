import sys,json,urllib.request,urllib.parse,time,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'.runtime/geospatial'))
import rasterio,numpy as np
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
G=json.loads((R.parent/'phase_02/pixel_coverage_results.json').read_text())['grid'];target=dict(crs=G['crs'],transform=from_origin(G['bounds'][0],G['bounds'][3],30,30),width=G['width'],height=G['height'])
geom=json.loads((R.parent/'phase_01/bengaluru_study_aoi_v1.geojson').read_text())['features'][0]['geometry'];inside=geometry_mask([transform_geom('EPSG:4326',G['crs'],geom)],(G['height'],G['width']),target['transform'],invert=True)
token=json.loads((R/'.hls_access.json').read_text())['token'];token_lock=threading.Lock()
def fetch(f):
 global token
 dest=R/'hls_staged'/f['id']/'Fmask.tif';dest.parent.mkdir(parents=True,exist_ok=True)
 if not dest.exists():
  u=f['assets']['Fmask']['href']
  with token_lock:
   if token is None:
    time.sleep(3)
    token=urllib.parse.urlsplit(json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?'+urllib.parse.urlencode({'href':u}),timeout=45))['href']).query
  signed=u+'?'+token
  with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MAX_RETRY='3'):
   with rasterio.open(signed) as src,WarpedVRT(src,**target,nodata=255) as v:
    a=v.read(1)
   with rasterio.open(dest,'w',driver='GTiff',**target,count=1,dtype='uint8',nodata=255,compress='deflate') as dst:dst.write(a,1)
 with rasterio.open(dest) as src:a=src.read(1)
 valid=(a!=255)&((a&31)==0)&(((a>>6)&3)!=3)
 print('QA',f['id'],flush=True)
 return f['properties']['datetime'][:10],valid
report=[]
for year in [2025,2026]:
 features=json.loads((R/f'hls_s30_{year}.json').read_text())['features'];daily={}
 with ThreadPoolExecutor(max_workers=4) as pool:
  for date,valid in pool.map(fetch,features):
   if date not in daily:daily[date]=valid
   else:daily[date]|=valid
 n=np.stack(list(daily.values())).sum(axis=0)
 item={'year':year,'items':len(features),'independent_dates':len(daily),'three_date_coverage_pct':float(100*((n>=3)&inside).sum()/inside.sum())};report.append(item);print(json.dumps(item),flush=True)
 (R/'hls_quality_coverage.json').write_text(json.dumps(report,indent=2)+'\n')
