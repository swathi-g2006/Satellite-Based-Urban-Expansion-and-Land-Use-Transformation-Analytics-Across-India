"""Screen an identical January-June Landsat window for every epoch."""
import sys,json,urllib.request,urllib.parse,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent;W=R.parent;sys.path.insert(0,str(W/'.runtime/geospatial'));sys.path.insert(0,str(R))
import rasterio,numpy as np
from rasterio.vrt import WarpedVRT
from preprocess import mask
from stage_imagery import target
u='https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2'
token=json.load(urllib.request.urlopen(u,timeout=45))['token']
report=[];selected={}
def stage_quality(s):
 folder=R/'wider_window/staged'/s['id'];folder.mkdir(parents=True,exist_ok=True)
 atm='atmos_opacity' if s['platform'] in ['LANDSAT_5','LANDSAT_7'] else next(k for k,v in s['assets'].items() if 'SR_QA_AEROSOL' in v)
 files={}
 for key in ['qa_pixel','qa_radsat',atm]:
  name='atmospheric' if key==atm else key;p=folder/(name+'.tif');qa=key in ['qa_pixel','qa_radsat'];nd=65535 if qa else (-9999 if atm=='atmos_opacity' else 255);dtype='uint16' if qa else ('int16' if atm=='atmos_opacity' else 'uint8')
  if not p.exists():
   url=s['assets'][key].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')+'?'+token
   for attempt in range(4):
    try:
     with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MAX_RETRY='2'):
      with rasterio.open(url) as src,WarpedVRT(src,**target,dtype=dtype,nodata=nd) as v:a=v.read(1)
     temp=p.with_suffix('.tmp.tif')
     with rasterio.open(temp,'w',driver='GTiff',**target,count=1,dtype=dtype,nodata=nd,compress='deflate') as dst:dst.write(a,1)
     temp.replace(p);break
    except Exception:
     if attempt==3:raise
     time.sleep(2**attempt)
  with rasterio.open(p) as src:files[name]=src.read(1)
 valid=mask(files['qa_pixel'],files['qa_radsat'],s['platform'],files['atmospheric'])&(files['qa_pixel']!=65535)&(files['qa_radsat']!=65535)
 print('SCREENED',s['id'],flush=True);return s['datetime'][:10],valid
for year in [2010,2015,2020,2025,2026]:
 rows=json.loads((W/f'phase_02/scenes_{year}.json').read_text());rows=[s for s in rows if 4<=int(s['datetime'][5:7])<=6 and s['landsat_collection_category']=='T1' and s['platform'] in (['LANDSAT_5','LANDSAT_7'] if year==2010 else (['LANDSAT_7','LANDSAT_8'] if year==2015 else ['LANDSAT_8','LANDSAT_9']))]
 selected[str(year)]=rows
 with rasterio.open(R/f'outputs/{year}/valid_observation_count.tif') as src:n=src.read(1)
 inside=n!=65535;n=n.astype('uint32');n[~inside]=0;daily={}
 with ThreadPoolExecutor(max_workers=3) as pool:
  for date,valid in pool.map(stage_quality,rows):
   if date not in daily:daily[date]=valid
   else:daily[date]|=valid
 for valid in daily.values():n+=valid
 item={'year':year,'additional_scenes':len(rows),'additional_dates':len(daily),'quality_only_coverage_upper_bound_pct':float(100*((n>=3)&inside).sum()/inside.sum())};report.append(item);print(json.dumps(item),flush=True)
 (R/'wider_window/screening_results_jan_jun.json').write_text(json.dumps(report,indent=2)+'\n');(R/'wider_window/candidates_jan_jun.json').write_text(json.dumps(selected,indent=2)+'\n')
