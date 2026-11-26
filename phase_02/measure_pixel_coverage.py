"""Measure conservative QA-screened observation counts on the frozen 30 m grid."""
import sys, json, math, time, urllib.request, urllib.parse, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
ROOT=Path(__file__).resolve().parent; WORK=ROOT.parent
sys.path.insert(0,str(WORK/'.runtime/geospatial'))
import numpy as np
import rasterio
from rasterio.warp import transform_bounds, reproject, Resampling
from rasterio.transform import from_origin
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom

CACHE=ROOT/'qa_cache'; CACHE.mkdir(exist_ok=True)
PRODUCTS=ROOT/'coverage'; PRODUCTS.mkdir(exist_ok=True)
TOKEN_LOCK=Lock()
TOKEN_QUERY=None
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
def fetch(scene,key):
    target=CACHE/(scene['id']+'_'+key+'.tif')
    if target.exists():return target
    public=scene['assets'][key].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
    for attempt in range(3):
        try:
            global TOKEN_QUERY
            with TOKEN_LOCK:
                if TOKEN_QUERY is None:
                    signed=json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?'+urllib.parse.urlencode({'href':public}),timeout=30))['href']
                    TOKEN_QUERY=urllib.parse.urlsplit(signed).query
                    if urllib.parse.parse_qs(TOKEN_QUERY).get('sr')!=['c']:raise ValueError('Expected public container-scoped token')
            signed=public+'?'+TOKEN_QUERY
            with urllib.request.urlopen(signed,timeout=45) as response:
                data=response.read(30_000_001)
            if len(data)>30_000_000:raise ValueError('QA download exceeds 30 MB safety limit')
            if data[:4] not in [b'II*\x00',b'MM\x00*',b'II+\x00',b'MM\x00+']:raise ValueError('Not TIFF')
            temp=target.with_suffix('.tmp'); temp.write_bytes(data); temp.replace(target)
            return target
        except Exception:
            if attempt==2:raise
            time.sleep(5*(attempt+1))

geometry=json.loads((WORK/'phase_01/bengaluru_study_aoi_v1.geojson').read_text())['features'][0]['geometry']
bounds=transform_bounds('EPSG:4326','EPSG:32643',77.3,12.7,77.9,13.3,densify_pts=41)
left,bottom=math.floor(bounds[0]/30)*30,math.floor(bounds[1]/30)*30
right,top=math.ceil(bounds[2]/30)*30,math.ceil(bounds[3]/30)*30
width,height=int((right-left)/30),int((top-bottom)/30)
transform=from_origin(left,top,30,30)
aoi=geometry_mask([transform_geom('EPSG:4326','EPSG:32643',geometry)],(height,width),transform,invert=True)
profile={'driver':'GTiff','height':height,'width':width,'count':1,'dtype':'uint16','crs':'EPSG:32643','transform':transform,'compress':'deflate','nodata':65535}
metrics=[]; maps={}; manifest=[]
for year in [2010,2015,2020,2025,2026]:
    started=time.perf_counter()
    source=json.loads((ROOT/f'priority_scenes_{year}.json').read_text())['scenes']
    if year==2010:
        source=[s for s in json.loads((ROOT/'scenes_2010.json').read_text()) if s['platform'] in ['LANDSAT_5','LANDSAT_7'] and 1<=int(s['datetime'][5:7])<=3]
    scenes=[s for s in source if s['landsat_collection_category']=='T1']
    counts=np.zeros((height,width),dtype=np.uint16); errors=[]; date_masks={}
    def download(s):
        try:return s,fetch(s,'qa_pixel'),fetch(s,'qa_radsat'),None
        except Exception as e:return s,None,None,str(e)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for s,pixel,sat,error in pool.map(download,scenes):
            if error:errors.append({'id':s['id'],'error':error});continue
            with rasterio.open(pixel) as src:
                qa=src.read(1)
                bad_bits=(1<<0)|(1<<1)|(1<<3)|(1<<4)|(1<<5)
                if s['platform'] in ['LANDSAT_8','LANDSAT_9']:bad_bits|=(1<<2)
                with rasterio.open(sat) as rs:
                    saturation=rs.read(1)
                    assert saturation.shape==qa.shape
                valid=((qa & bad_bits)==0)&(saturation==0)
                projected=np.zeros((height,width),dtype=np.uint8)
                reproject(valid.astype(np.uint8),projected,src_transform=src.transform,src_crs=src.crs,dst_transform=transform,dst_crs='EPSG:32643',src_nodata=0,dst_nodata=0,resampling=Resampling.nearest,num_threads=2)
            date=s['datetime'][:10]
            if date not in date_masks:date_masks[date]=projected.astype(bool)
            else:date_masks[date]|=projected.astype(bool)
            manifest.append({'year':year,'id':s['id'],'date':date,'platform':s['platform'],'qa_pixel_file':str(pixel.relative_to(WORK)),'qa_radsat_file':str(sat.relative_to(WORK)),'qa_pixel_bytes':pixel.stat().st_size,'qa_radsat_bytes':sat.stat().st_size})
    for valid in date_masks.values():counts+=valid
    usable=(counts>=3)&aoi; maps[year]=usable
    written=counts.copy(); written[~aoi]=65535
    with rasterio.open(PRODUCTS/f'valid_observation_count_{year}.tif','w',**profile) as dst:dst.write(written,1)
    metric={'year':year,'selected_scenes':len(scenes),'processed_scenes':len(scenes)-len(errors),'unique_acquisition_dates':len(date_masks),'aoi_grid_pixels':int(aoi.sum()),'at_least_one_QA_valid_observation_pct':float(100*np.count_nonzero((counts>=1)&aoi)/aoi.sum()),'at_least_three_QA_valid_observations_pct':float(100*usable.sum()/aoi.sum()),'minimum_observations_inside_aoi':int(counts[aoi].min()),'median_observations_inside_aoi':float(np.median(counts[aoi])),'qa_coverage_gate_pass':bool(usable.sum()/aoi.sum()>=.9 and not errors),'elapsed_seconds':round(time.perf_counter()-started,2),'errors':errors,'spectral_and_aerosol_checks':'not_yet_assessed'}
    metrics.append(metric);save(PRODUCTS/f'metrics_{year}.json',metric)
    print(json.dumps(metric),flush=True)
pairs=[]
for first,last in [(2010,2015),(2015,2020),(2020,2025),(2025,2026),(2010,2026)]:
    pct=float(100*np.count_nonzero(maps[first]&maps[last])/aoi.sum());pairs.append({'first':first,'last':last,'common_three_observation_QA_valid_coverage_pct':pct,'qa_coverage_gate_pass':pct>=90})
result={'status':'QA_coverage_measured','method':'Nearest-neighbor QA masks on frozen 30m grid; valid observations unioned by acquisition date; percentage of AOI pixel centers','aoi_sha256':hashlib.sha256((WORK/'phase_01/bengaluru_study_aoi_v1.geojson').read_bytes()).hexdigest(),'grid':{'crs':'EPSG:32643','resolution_m':30,'width':width,'height':height,'bounds':[left,bottom,right,top]},'selection':'Tier 1 January to March; 2010 uses all Landsat 5 and supplemental Landsat 7 scenes with pixel gap masking; later years use preferred sensors with scene cloud at most 20 percent','invalid_conditions':['fill','dilated cloud','cloud','cloud shadow','snow','cirrus for Landsat 8 and 9','any radiometric saturation or sensor-quality flag'],'epochs':metrics,'pairs':pairs,'limitations':['QA coverage is not classification accuracy.','Surface reflectance band fill and atmospheric quality need additional checks before production composites.','Pixel-count coverage is not a geodesic area estimate.'],'download_bytes':sum(r['qa_pixel_bytes']+r['qa_radsat_bytes'] for r in manifest)}
save(ROOT/'pixel_coverage_results.json',result);save(ROOT/'qa_download_manifest.json',manifest)
print('DONE',json.dumps({'download_bytes':result['download_bytes'],'pairs':pairs}),flush=True)
