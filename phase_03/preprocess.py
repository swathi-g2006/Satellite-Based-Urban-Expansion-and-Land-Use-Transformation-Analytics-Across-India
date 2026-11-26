"""Local, blockwise Landsat C2 L2 preprocessing. No implicit downloads."""
import sys,json,argparse,hashlib,warnings
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from contextlib import ExitStack

BANDS=['blue','green','red','nir08','swir16','swir22']
def mask(qa,sat,platform,atmos):
 if platform=="SENTINEL_2":return np.isin(qa,[4,5,6])&(atmos>0)&(atmos<=300)
 bits=1|2|8|16|32
 if platform in ['LANDSAT_8','LANDSAT_9']:bits|=4
 valid=((qa&bits)==0)&(sat==0)
 if platform in ['LANDSAT_8','LANDSAT_9']:
  valid&=((atmos&1)==0)&(((atmos>>6)&3)!=3)
 else:valid&=(atmos>=0)&(atmos<=300)
 return valid

def run(manifest_path,out):
 manifest=json.loads(manifest_path.read_text());out.mkdir(parents=True,exist_ok=True)
 if not manifest.get('scenes'):raise ValueError('No scenes supplied; stage local reflectance and atmospheric files first')
 geometry=json.loads((ROOT/'phase_01/bengaluru_study_aoi_v1.geojson').read_text())['features'][0]['geometry']
 grid=json.loads((ROOT/'phase_02/pixel_coverage_results.json').read_text())['grid']
 transform=from_origin(grid['bounds'][0],grid['bounds'][3],30,30)
 target=dict(crs=grid['crs'],transform=transform,width=grid['width'],height=grid['height'])
 profile=dict(driver='GTiff',**target,count=6,dtype='float32',nodata=-9999,compress='deflate',tiled=True,blockxsize=256,blockysize=256)
 epoch=manifest['year'];scenes=manifest['scenes']
 dates=[s['date'] for s in scenes]
 for s in scenes:
  if int(s['date'][:4])!=epoch or not 1<=int(s['date'][5:7])<=3:raise ValueError('Scene outside approved epoch window')
  for k in BANDS+['qa_pixel','qa_radsat','atmospheric']:
   p=Path(s['files'][k]);p=p if p.is_absolute() else ROOT/p
   if not p.is_file():raise FileNotFoundError(p)
 with ExitStack() as stack:
  inputs=[]
  for s in scenes:
   readers={}
   for k in BANDS+['qa_pixel','qa_radsat','atmospheric']:
    path=Path(s['files'][k]);path=path if path.is_absolute() else ROOT/path
    source=stack.enter_context(rasterio.open(path))
    # QA products commonly have no declared nodata. Preserve zero as a valid
    # cloud-free value and use an explicit destination sentinel for uncovered
    # pixels after reprojection.
    is_qa=k in ['qa_pixel','qa_radsat']
    readers[k]=stack.enter_context(WarpedVRT(
     source,**target,resampling=Resampling.nearest,
     src_nodata=source.nodata,
     nodata=65535 if is_qa else (0 if k in BANDS else -9999)))
   inputs.append((s,readers))
  sr=stack.enter_context(rasterio.open(out/'surface_reflectance.tif','w',**profile))
  ip=profile.copy();ip['count']=3
  indices=stack.enter_context(rasterio.open(out/'spectral_indices.tif','w',**ip))
  cp=profile.copy();cp.update(count=1,dtype='uint16',nodata=65535)
  counts=stack.enter_context(rasterio.open(out/'valid_observation_count.tif','w',**cp))
  total=usable=0
  for _,window in sr.block_windows(1):
   # Mosaic overlapping path/row scenes by date so each acquisition contributes once.
   daily={}
   for scene,r in inputs:
    raw=np.stack([r[b].read(1,window=window) for b in BANDS])
    qa=r['qa_pixel'].read(1,window=window);sat=r['qa_radsat'].read(1,window=window);atmos=r['atmospheric'].read(1,window=window)
    valid=mask(qa,sat,scene['platform'],atmos)&np.all((raw!=0)&(raw!=65535),axis=0)
    valid &= (qa!=65535)&(sat!=65535)&(atmos!=-9999)
    scaled=raw.astype('float32')*(.0001 if scene['platform']=='SENTINEL_2' else .0000275)-(.1 if scene['platform']=='SENTINEL_2' else .2);scaled[:,~valid]=np.nan
    if scene['date'] not in daily:daily[scene['date']]=scaled
    else:
     old=daily[scene['date']];take=np.isnan(old[0])&np.isfinite(scaled[0]);old[:,take]=scaled[:,take]
   obs=list(daily.values())
   cube=np.stack(obs);n=np.isfinite(cube[:,0]).sum(axis=0).astype('uint16')
   inside=geometry_mask([transform_geom('EPSG:4326',grid['crs'],geometry)],n.shape,rasterio.windows.transform(window,transform),invert=True)
   good=(n>=3)&inside;total+=int(inside.sum());usable+=int(good.sum())
   with warnings.catch_warnings():
    warnings.simplefilter('ignore',RuntimeWarning);composite=np.nanmedian(cube,axis=0)
   blue,green,red,nir,swir1,swir2=composite
   ix=[]
   for a,b in [(nir,red),(swir1,nir),(green,swir1)]:
    den=a+b;v=np.full(a.shape,-9999,dtype='float32');ok=good&np.isfinite(den)&(np.abs(den)>1e-6);np.divide(a-b,den,out=v,where=ok);ix.append(v)
   composite[:,~good]=-9999;n[~inside]=65535
   sr.write(composite,window=window);indices.write(np.stack(ix),window=window);counts.write(n,1,window=window)
  for i,name in enumerate(BANDS,1):sr.set_band_description(i,name)
  for i,name in enumerate(['NDVI','NDBI','MNDWI'],1):indices.set_band_description(i,name)
 expected={e['id'] for e in json.loads((ROOT/'phase_02/qa_download_manifest.json').read_text()) if e['year']==epoch}
 full_season=expected.issubset({s['source_id'] for s in scenes})
 report={'year':epoch,'status':'full_season_candidate_pending_review' if full_season else 'representative_pilot_composite_not_full_season','full_selected_season':full_season,'coverage_pct':100*usable/total,'coverage_gate_pass':usable/total>=.9,'scene_count':len(scenes),'observations':len(set(dates)),'observation_dates':sorted(set(dates)),'manifest_sha256':hashlib.sha256(manifest_path.read_bytes()).hexdigest(),'method':'Same-date path/row scenes mosaicked by first valid pixel, then per-band seasonal median; minimum three independent dates; nearest grid alignment','cross_sensor_harmonization':'Not validated; required before historical change interpretation','independent_validation':'Pending Phase 2 reference readiness'}
 (out/'provenance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.manifest,a.output)
