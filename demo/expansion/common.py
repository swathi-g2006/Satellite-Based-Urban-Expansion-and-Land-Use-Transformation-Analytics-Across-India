"""Shared, explicit city/grid configuration for provisional expansion only."""
import sys,json,hashlib,time,urllib.request,urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np,rasterio
from rasterio.transform import from_origin
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
YEARS=[2010,2015,2020,2025,2026]
PAIRS=[(a,b) for i,a in enumerate([2010,2015,2020,2025,2026]) for b in [2010,2015,2020,2025,2026][i+1:]]
BANDS=['blue','green','red','nir08','swir16','swir22']
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p,obj):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.partial');tmp.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8');tmp.replace(p)
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def config(city):
 c=read(ROOT/f'phase_08/city_configs/{city}.json')
 if digest(ROOT/c['aoi_file'])!=c['aoi_sha256']:raise ValueError('Frozen AOI checksum mismatch')
 return c
def profile(c,count=1,dtype='uint8',nodata=0):
 g=c['grid'];return dict(driver='GTiff',crs=g['crs'],transform=from_origin(g['bounds'][0],g['bounds'][3],30,30),width=g['width'],height=g['height'],count=count,dtype=dtype,nodata=nodata,tiled=True,blockxsize=256,blockysize=256,compress='deflate')
def inside(c):
 p=profile(c);geo=read(ROOT/c['aoi_file']);shapes=[transform_geom('EPSG:4326',p['crs'],f['geometry']) for f in geo['features']]
 return geometry_mask(shapes,(p['height'],p['width']),p['transform'],invert=True)
def getjson(url):
 for attempt in range(6):
  try:
   with urllib.request.urlopen(url,timeout=90) as r:return json.load(r)
  except Exception:
   if attempt==5:raise
   time.sleep(min(2**attempt,20))
def catalog(city,year,collection='landsat-c2-l2'):
 c=config(city);p=ROOT/f'demo/expansion/{city}/catalog/{collection}_{year}_jan_may.json'
 if p.exists():return read(p)['features']
 params={'collections':collection,'bbox':','.join(map(str,c['bbox_crs84'])),'limit':250}
 if collection=='landsat-c2-l2':params['datetime']=f'{year}-01-01T00:00:00Z/{year}-05-31T23:59:59Z'
 else:params['datetime']=f'{year}-01-01T00:00:00Z/{year}-12-31T23:59:59Z'
 url='https://planetarycomputer.microsoft.com/api/stac/v1/search?'+urllib.parse.urlencode(params);features=[]
 while url:
  d=getjson(url);features+=d['features'];url=next((l['href'] for l in d.get('links',[]) if l['rel']=='next'),None)
 save(p,{'features':features,'query':params,'source':'Microsoft Planetary Computer STAC','independent_validation':False});return features
def crop(item,collection,keys,bounds,shape,crs,dest):
 """Download exact-size tiles; validate complete TIFF before checkpointing."""
 dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True);height,width=shape
 def valid(path):
  try:
   with rasterio.open(path) as s:
    if s.shape!=shape or s.count!=len(keys) or str(s.crs)!=crs or not np.allclose(s.bounds,bounds,atol=.001):return False
    s.read();return True
  except Exception:return False
 if dest.exists() and valid(dest):return dest
 params=[('collection',collection),('item',item['id']),('coord_crs',crs),('dst_crs',crs),('unscale','false'),('return_mask','false'),('resampling','nearest'),('reproject','nearest')]+[('assets',k) for k in keys]
 endpoint='https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/'+','.join(map(str,bounds))+f'/{width}x{height}.tif?'
 for attempt in range(7):
  tmp=dest.with_suffix('.partial.tif')
  try:
   url=endpoint+urllib.parse.urlencode(params+[('request_version',str(time.time_ns()))])
   with urllib.request.urlopen(url,timeout=180) as response,tmp.open('wb') as f:
    expected=response.headers.get('Content-Length');size=0
    while True:
     block=response.read(1024*1024)
     if not block:break
     f.write(block);size+=len(block)
     if size>350_000_000:raise ValueError('Unexpected crop size')
   if expected and size!=int(expected):raise ValueError('Truncated transfer')
   if not valid(tmp):raise ValueError('Incomplete TIFF or incorrect grid')
   tmp.replace(dest);return dest
  except Exception as exc:
   print('CROP RETRY',dest.name,attempt+1,type(exc).__name__,str(exc)[:160],flush=True)
   if attempt==6:raise
   time.sleep(min(2**attempt,20))
def write_raster(path,values,c,nodata=0):
 if values.ndim==2:values=values[None]
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.partial.tif')
 with rasterio.open(tmp,'w',**profile(c,len(values),str(values.dtype),nodata)) as dst:
  dst.write(values);dst.update_tags(result_status='PROVISIONAL_DEMONSTRATION',independent_validation='false',city=c['city_id'])
 tmp.replace(path)
