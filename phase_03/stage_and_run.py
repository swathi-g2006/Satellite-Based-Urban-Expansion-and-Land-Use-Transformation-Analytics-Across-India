import json,sys,urllib.request,urllib.parse,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
R=Path(__file__).resolve().parent;W=R.parent
sys.path.insert(0,str(W/'.runtime/geospatial'));sys.path.insert(0,str(R))
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from preprocess import run
sources={}
for p in (W/'phase_02/catalog_responses').glob('*.json'):
 for f in json.loads(p.read_text()).get('features',[]):sources[f['id']]=f
selected=json.loads((W/'phase_02/qa_download_manifest.json').read_text())
grid=json.loads((W/'phase_02/pixel_coverage_results.json').read_text())['grid']
target=dict(crs=grid['crs'],transform=from_origin(grid['bounds'][0],grid['bounds'][3],30,30),width=grid['width'],height=grid['height'])
token=None;lock=Lock()
def process(entry):
 global token
 scene=sources[entry['id']];folder=R/'staged'/entry['id'];folder.mkdir(parents=True,exist_ok=True)
 with lock:
  if token is None:
   href=scene['assets']['blue']['href'].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
   token=urllib.parse.urlsplit(json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?'+urllib.parse.urlencode({'href':href}),timeout=30))['href']).query
 files={'qa_pixel':entry['qa_pixel_file'],'qa_radsat':entry['qa_radsat_file']}
 atmkey='atmos_opacity' if entry['platform'] in ['LANDSAT_5','LANDSAT_7'] else 'qa_aerosol'
 keys=['blue','green','red','nir08','swir16','swir22',atmkey]
 for key in keys:
  name='atmospheric' if key==atmkey else key;dest=folder/(name+'.tif')
  if not dest.exists():
   href=scene['assets'][key]['href'].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
   dtype='int16' if key=='atmos_opacity' else ('uint8' if key=='qa_aerosol' else 'uint16');nodata=-9999 if key=='atmos_opacity' else (255 if key=='qa_aerosol' else 0)
   with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.TIF,.tif'):
    with rasterio.open(href+'?'+token) as src, WarpedVRT(src,**target,dtype=dtype,resampling=Resampling.nearest,nodata=nodata) as vrt:
     profile=dict(driver='GTiff',**target,count=1,dtype=dtype,nodata=nodata,compress='deflate',tiled=True);temp=dest.with_suffix('.tmp.tif')
     with rasterio.open(temp,'w',**profile) as dst:
      for _,window in dst.block_windows(1):dst.write(vrt.read(1,window=window),1,window=window)
     temp.replace(dest)
  files[name]=str(dest.relative_to(W))
 return {'date':entry['date'],'platform':entry['platform'],'source_id':entry['id'],'files':files}
for year in [2010,2015,2020,2025,2026]:
 entries=[e for e in selected if e['year']==year]
 if year==2010:entries=entries[:3]
 print('STAGING',year,len(entries),flush=True);start=time.perf_counter()
 with ThreadPoolExecutor(max_workers=2) as pool:scenes=list(pool.map(process,entries))
 manifest=R/f'manifest_{year}.json';manifest.write_text(json.dumps({'year':year,'scenes':scenes},indent=2)+'\n')
 print('COMPOSITING',year,flush=True);run(manifest,R/'outputs'/str(year));print('COMPLETE',year,round(time.perf_counter()-start,1),flush=True)
print('ALL_EPOCHS_COMPLETE')
