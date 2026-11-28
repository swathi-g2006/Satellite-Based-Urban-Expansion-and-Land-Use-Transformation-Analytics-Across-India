"""Lossless full-AOI reads from public cloud-optimized assets, with band checkpoints."""
from common import *
from concurrent.futures import ThreadPoolExecutor
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from threading import Lock
from datetime import datetime
_TOKENS={}
_TOKEN_LOCK=Lock()

def signed_asset(href):
 parts=urllib.parse.urlsplit(href);account=parts.hostname.split('.')[0];container=parts.path.lstrip('/').split('/')[0];key=(account,container)
 with _TOKEN_LOCK:
  cached=_TOKENS.get(key)
  if cached and time.time()<cached['until']:token=cached['token']
  else:
   endpoint=f'https://planetarycomputer.microsoft.com/api/sas/v1/token/{account}/{container}'
   for attempt in range(12):
    try:
     with urllib.request.urlopen(endpoint+'?request_version='+str(time.time_ns()),timeout=45) as response:record=json.load(response)
     expiry=datetime.fromisoformat(record['msft:expiry'].replace('Z','+00:00')).timestamp()
     if expiry<=time.time()+60:raise ValueError('Read token is already expired')
     token=record['token'];_TOKENS[key]={'token':token,'until':min(time.time()+1200,expiry-60)};break
    except urllib.error.HTTPError as exc:
     if attempt==11:raise RuntimeError('Shared public read-token acquisition exhausted') from None
     delay=exc.headers.get('Retry-After','60')
     try:delay=max(5,min(60,int(delay)))
     except ValueError:delay=60
     print('SHARED TOKEN RETRY',account,exc.code,'waiting_seconds',delay,flush=True);time.sleep(delay)
    except Exception:
     if attempt==11:raise RuntimeError('Shared public read-token acquisition exhausted') from None
     time.sleep(min(2**attempt,30))
 return href+('&' if parts.query else '?')+token

def stage_direct(f,c,keys,destination):
 folder=ROOT/f'demo/expansion/{c["city_id"]}/direct_bands/{f["id"]}';folder.mkdir(parents=True,exist_ok=True);target=profile(c);grid={k:target[k] for k in ['crs','transform','width','height']}
 def download(key):
  dest=folder/f'{key}.tif';record=dest.with_suffix('.json');dtype='int32' if key=='atmos_opacity' else 'uint16';nodata=-9999 if key=='atmos_opacity' else (65535 if key.startswith('qa_') else 0);policy='qa_preserve_zero_v1' if key.startswith('qa_') else 'raw_reflectance_v1'
  if dest.exists() and record.exists() and read(record).get('sha256')==digest(dest) and read(record).get('policy','raw_reflectance_v1')==policy:
   with rasterio.open(dest) as s:
    if s.shape!=(grid['height'],grid['width']) or s.transform!=grid['transform'] or str(s.crs)!=grid['crs']:raise ValueError('Direct band checkpoint grid mismatch')
    s.read(1)
   return dest
  for attempt in range(5):
   try:
    started=time.time();signed=signed_asset(f['assets'][key]['href'])
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='35',GDAL_HTTP_CONNECTTIMEOUT='15',GDAL_HTTP_MAX_RETRY='1',GDAL_HTTP_RETRY_DELAY='1',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.TIF,.tif',GDAL_HTTP_MULTIPLEX='YES',GDAL_HTTP_VERSION='2'):
     with rasterio.open(signed) as src:
      options={'src_nodata':255 if key=='qa_aerosol' else 65535} if key.startswith('qa_') else {}
      with WarpedVRT(src,**grid,dtype=dtype,resampling=Resampling.nearest,nodata=nodata,**options) as vrt:values=vrt.read(1)
    tmp=dest.with_suffix('.partial.tif');p=target.copy();p.update(dtype=dtype,nodata=None)
    with rasterio.open(tmp,'w',**p) as dst:dst.write(values,1);dst.set_band_description(1,key)
    with rasterio.open(tmp) as src:
     if not np.array_equal(src.read(1),values):raise ValueError('Direct band write verification failed')
    tmp.replace(dest);save(record,{'source_id':f['id'],'asset':key,'policy':policy,'source_href':f['assets'][key]['href'],'sha256':digest(dest),'method':'Full AOI nearest WarpedVRT read from signed source COG; no reflectance scaling at staging','seconds':time.time()-started})
    print('DIRECT BAND VERIFIED',c['city_id'],f['id'],key,round(time.time()-started,1),flush=True);return dest
   except Exception as exc:
    print('DIRECT BAND RETRY',f['id'],key,attempt+1,type(exc).__name__,flush=True)
    if attempt==4:raise RuntimeError(f'Direct source read failed: {f["id"]} {key}') from None
    time.sleep(min(2**attempt,12))
 with ThreadPoolExecutor(max_workers=4) as pool:paths=list(pool.map(download,keys))
 destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True);tmp=destination.with_suffix('.direct.partial.tif');p=target.copy();p.update(count=len(keys),dtype='uint16',nodata=None)
 with rasterio.open(tmp,'w',**p) as dst:
  for j,(key,path) in enumerate(zip(keys,paths),1):
   with rasterio.open(path) as src:dst.write(src.read(1).astype('uint16'),j)
   dst.set_band_description(j,key)
 with rasterio.open(tmp) as src:src.read()
 tmp.replace(destination);return destination
