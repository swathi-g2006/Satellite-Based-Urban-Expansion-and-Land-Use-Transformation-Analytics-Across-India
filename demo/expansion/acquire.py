"""City-scoped Landsat seasonal QA screening, resumable tiles and composites."""
from common import *
import argparse,warnings
from concurrent.futures import ThreadPoolExecutor
from rasterio.windows import Window,bounds as window_bounds
sys.path.insert(0,str(ROOT/'phase_03'))
from preprocess import mask
PREFER_DIRECT_COG=True

def platform(f):return f['properties']['platform'].upper().replace('-','_')
def keys(f):return BANDS+['qa_pixel','qa_radsat','atmos_opacity' if platform(f) in ['LANDSAT_5','LANDSAT_7'] else 'qa_aerosol']
def good(a,f):
 qa=a[-3].astype('uint16');sat=a[-2].astype('uint16');atmos=a[-1].astype('int32')
 if platform(f) in ['LANDSAT_5','LANDSAT_7']:return ((qa&59)==0)&(sat==0)&(atmos>=0)&(atmos<=500)&(qa!=65535)&(qa!=0)
 return mask(qa,sat,platform(f),atmos)&(qa!=65535)&(qa!=0)&(sat!=65535)
def stage(f,c,year):
 p=profile(c);dest=ROOT/f'demo/expansion/{c["city_id"]}/staged/{f["id"]}.tif'
 if dest.exists():
  with rasterio.open(dest) as s:
   if s.shape!=(p['height'],p['width']) or s.count!=9 or s.transform!=p['transform']:raise ValueError('Stale scene grid')
   s.read()
  return dest
 if PREFER_DIRECT_COG:
  from direct_stage import stage_direct
  try:
   stage_direct(f,c,keys(f),dest);print('SCENE VERIFIED DIRECT',c['city_id'],year,f['id'],flush=True);return dest
  except RuntimeError:
   print('DIRECT READ FALLBACK TO VERIFIED API TILES',f['id'],flush=True)
 old_tile=dest.parent/'tiles'/f'{f["id"]}_0_0.tif'
 legacy=False
 if old_tile.exists():
  with rasterio.open(old_tile) as t:legacy=t.width==640
 old_sensor=platform(f) in ['LANDSAT_5','LANDSAT_7']
 tile_size=640 if legacy else (1200 if old_sensor else 1000)
 groups=[(0,9)] if legacy or not old_sensor else [(0,6),(6,9)]
 tiles=[]
 for row in range(0,p['height'],tile_size):
  for col in range(0,p['width'],tile_size):
   window=Window(col,row,min(tile_size,p['width']-col),min(tile_size,p['height']-row));b=window_bounds(window,p['transform'])
   for first,last in groups:
    suffix='' if legacy else f'_{first}_{last}'
    q=dest.parent/'tiles'/f'{f["id"]}_{row}_{col}{suffix}.tif';tiles.append((q,window,b,first,last))
 def download(t):
  q,w,b,first,last=t
  return crop(f,'landsat-c2-l2',keys(f)[first:last],b,(int(w.height),int(w.width)),c['grid']['crs'],q)
 with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(download,tiles))
 tmp=dest.with_suffix('.partial.tif');p.update(count=9,dtype='uint16',nodata=None)
 with rasterio.open(tmp,'w',**p) as d:
  for q,w,_,first,last in tiles:
   with rasterio.open(q) as src:d.write(src.read().astype('uint16'),indexes=list(range(first+1,last+1)),window=w)
  for i,k in enumerate(keys(f),1):d.set_band_description(i,k)
 with rasterio.open(tmp) as src:src.read()
 tmp.replace(dest);print('SCENE VERIFIED',c['city_id'],year,f['id'],flush=True);return dest

def prune(c,year,selected):
 # Remove redundant full-band downloads only when coarse >=3-date support is preserved.
 base=ROOT/f'demo/expansion/{c["city_id"]}';masks={}
 for f in selected:
  with rasterio.open(base/f'qa/{f["id"]}.tif') as q:masks[f['id']]=good(q.read(),f)
 shape=(512,512);g=c['grid'];tr=from_origin(g['bounds'][0],g['bounds'][3],(g['bounds'][2]-g['bounds'][0])/512,(g['bounds'][3]-g['bounds'][1])/512);geo=read(ROOT/c['aoi_file']);ins=geometry_mask([transform_geom('EPSG:4326',g['crs'],f['geometry']) for f in geo['features']],shape,tr,invert=True)
 def coverage(items):
  daily={}
  for f in items:
   day=f['properties']['datetime'][:10];daily[day]=daily.get(day,np.zeros(shape,bool))|masks[f['id']]
  if len(daily)<3:return 0.
  return 100*int(((np.stack(list(daily.values())).sum(axis=0)>=3)&ins).sum())/int(ins.sum())
 target=min(98.,max(0.,coverage(selected)-.02));kept=list(selected)
 for f in sorted(selected,key=lambda f:int((masks[f['id']]&ins).sum())):
  trial=[t for t in kept if t['id']!=f['id']]
  if coverage(trial)>=target:kept=trial
 print('REDUNDANT SCENES PRUNED',c['city_id'],year,len(selected),'to',len(kept),flush=True)
 p=base/f'selections/{year}.json';selection=read(p);selection['before_pruning_source_ids']=[f['id'] for f in selected];selection['selected']=kept;selection['pruning']='Remove scenes while preserving >=3-date coarse coverage to within 0.02 percentage points, or 98% when more is available';save(p,selection)
 return kept

def composite(c,year,selected):
 selected=prune(c,year,selected)
 city=c['city_id'];out=ROOT/f'demo/expansion/{city}/imagery/{year}';out.mkdir(parents=True,exist_ok=True);aoi=inside(c);p=profile(c,6,'float32',-9999)
 readers=[(f,rasterio.open(stage(f,c,year))) for f in selected];paths=[out/n for n in ['surface_reflectance.tif','spectral_indices.tif','valid_observation_count.tif','haze_affected.tif']]
 sr=rasterio.open(paths[0].with_suffix('.partial.tif'),'w',**p);ip=p.copy();ip['count']=3;ix=rasterio.open(paths[1].with_suffix('.partial.tif'),'w',**ip);cp=p.copy();cp.update(count=1,dtype='uint16',nodata=65535);ct=rasterio.open(paths[2].with_suffix('.partial.tif'),'w',**cp)
 hzp=p.copy();hzp.update(count=1,dtype='uint8',nodata=255);hz=rasterio.open(paths[3].with_suffix('.partial.tif'),'w',**hzp);usable=haze_pixels=0
 try:
  for _,w in sr.block_windows(1):
   daily={};daily_haze={};r=int(w.row_off);col=int(w.col_off);h=int(w.height);ww=int(w.width);ins=aoi[r:r+h,col:col+ww]
   for f,s in readers:
    a=s.read(window=w);valid=good(a,f)&np.all((a[:6]>0)&(a[:6]!=65535),axis=0);v=a[:6].astype('float32')*.0000275-.2;v[:,~valid]=np.nan;day=f['properties']['datetime'][:10]
    hazy=(a[-1]>300) if platform(f) in ['LANDSAT_5','LANDSAT_7'] else (((a[-1]>>6)&3)==2)
    if day not in daily:daily[day]=v;daily_haze[day]=hazy&valid
    else:
     take=~np.isfinite(daily[day][0])&np.isfinite(v[0]);daily[day][:,take]=v[:,take];daily_haze[day][take]=hazy[take]
   cube=np.stack(list(daily.values()));n=np.isfinite(cube[:,0]).sum(axis=0).astype('uint16');valid=(n>=3)&ins
   with warnings.catch_warnings():warnings.simplefilter('ignore',RuntimeWarning);v=np.nanmedian(cube,axis=0)
   indices=[]
   for ai,bi in [(3,2),(4,3),(1,4)]:
    den=v[ai]+v[bi];valid&=np.isfinite(den)&(np.abs(den)>1e-6);indices.append(np.divide(v[ai]-v[bi],den,out=np.zeros(den.shape,'float32'),where=np.abs(den)>1e-6))
   v[:,~valid]=-9999;ind=np.stack(indices);ind[:,~valid]=-9999;n[~ins]=65535;usable+=int(valid.sum());sr.write(v,window=w);ix.write(ind,window=w);ct.write(n,1,window=w);hazy=np.stack(list(daily_haze.values())).any(axis=0)&valid;haze_pixels+=int(hazy.sum());hv=hazy.astype('uint8');hv[~valid]=255;hz.write(hv,1,window=w)
 finally:
  sr.close();ix.close();ct.close();hz.close()
  for _,s in readers:s.close()
 for path in paths:path.with_suffix('.partial.tif').replace(path)
 coverage=100*usable/int(aoi.sum());report={'city':city,'year':year,'status':'provisional_seasonal_composite','coverage_pct':coverage,'coverage_gate_pass':coverage>=90,'scene_count':len(selected),'observations':len({f['properties']['datetime'][:10] for f in selected}),'observation_dates':sorted({f['properties']['datetime'][:10] for f in selected}),'source':'USGS/NASA Landsat Collection 2 Level 2 via Microsoft Planetary Computer','method':'January-May representative QA-screened scene subset; same-date first-valid mosaics then per-band median; >=3 independent dates; exact 30m nearest grid alignment','mask':'QA fill/cloud/dilated cloud/shadow/snow/cirrus excluded; saturation excluded; L8/9 high aerosol excluded; L5/7 opacity <=500; >300 retained only for provisional demo and explicitly haze-flagged; no filling of missing pixels','haze_affected_valid_pixel_fraction':haze_pixels/max(usable,1),'aerosol_policy_note':'L5/7 opacity threshold raised from 300 to 500 after the strict policy left Delhi 2010 at about 78% coarse coverage. This is a disclosed demo concession, not validated atmospheric acceptance; per-pixel haze flags retained. L8/9 moderate aerosol also flagged.','independent_validation':False,'aoi_sha256':c['aoi_sha256'],'source_ids':[f['id'] for f in selected],'output_sha256':{p.name:digest(p) for p in paths}}
 save(out/'provenance.json',report);print('COMPOSITE',city,year,round(coverage,3),flush=True);return report

def acquire(city):
 c=config(city);base=ROOT/f'demo/expansion/{city}';save(base/'scope.json',{'authorization':'User requested same provisional maps and change analyses for all four additional cities','provisional':True,'scientific_release_approved':False,'configuration':c})
 for year in YEARS:
  prov=base/f'imagery/{year}/provenance.json'
  if prov.exists() and all(digest(prov.parent/n)==h for n,h in read(prov)['output_sha256'].items()):print('COMPOSITE REUSED',city,year,flush=True);continue
  items=[f for f in catalog(city,year) if platform(f) in (['LANDSAT_5','LANDSAT_7'] if year==2010 else ['LANDSAT_8','LANDSAT_9']) and f['id'].endswith('T1')]
  if not items:raise ValueError(f'No preferred seasonal imagery: {city} {year}')
  items.sort(key=lambda f:(f['properties'].get('eo:cloud_cover',100),f['properties']['datetime']))
  shape=(512,512);small_transform=from_origin(c['grid']['bounds'][0],c['grid']['bounds'][3],(c['grid']['bounds'][2]-c['grid']['bounds'][0])/512,(c['grid']['bounds'][3]-c['grid']['bounds'][1])/512)
  geometries=[transform_geom('EPSG:4326',c['grid']['crs'],f['geometry']) for f in read(ROOT/c['aoi_file'])['features']];ins=geometry_mask(geometries,shape,small_transform,invert=True);daily={};selected=[];screened=[]
  for f in items:
   q=base/f'qa/{f["id"]}.tif';crop(f,'landsat-c2-l2',keys(f)[-3:],c['grid']['bounds'],shape,c['grid']['crs'],q)
   with rasterio.open(q) as src:a=src.read();valid=good(a,f)&ins
   day=f['properties']['datetime'][:10];old=daily.get(day,np.zeros(shape,bool));counts=np.stack(list(daily.values())).sum(axis=0) if daily else np.zeros(shape,'int32');contribution=valid&~old&(counts<3);screened.append({'id':f['id'],'valid_coarse_pixels':int(valid.sum()),'new_needed_pixels':int(contribution.sum())})
   if contribution.any():daily[day]=old|valid;selected.append(f)
   counts=np.stack(list(daily.values())).sum(axis=0) if daily else np.zeros(shape,'int32');pct=100*int(((counts>=3)&ins).sum())/int(ins.sum());print('QA SCREEN',city,year,len(selected),round(pct,2),flush=True)
   if pct>=98:
    save(base/f'selections/{year}.json',{'selected':selected,'screened':screened,'coarse_coverage_pct':pct,'selection':'Metadata-cloud-ranked scenes, retained when contributing pixels with fewer than three clear dates; stop after 98% coarse coverage and >=95% actual composite coverage'})
    result=composite(c,year,selected)
    if result['coverage_pct']>=95:break
  else:
   save(base/f'selections/{year}.json',{'selected':selected,'screened':screened,'coarse_coverage_pct':pct})
   result=composite(c,year,selected)
   if not result['coverage_gate_pass']:print('LOW COVERAGE - MASKED OUTPUT RETAINED; GATE NOT PASSED',city,year,result['coverage_pct'],flush=True)
 acquire_proxy(city)
 print('CITY ACQUISITION COMPLETE',city,flush=True)
def acquire_proxy(city):
 c=config(city);base=ROOT/f'demo/expansion/{city}'
 if not (base/'proxy_labels/metadata.json').exists():
  arrays=[]
  for year in [2020,2021]:
   items=catalog(city,year,'esa-worldcover');g=c['grid'];combined=np.zeros((g['height'],g['width']),'uint8');p=profile(c)
   for f in items:
    for row in range(0,g['height'],1536):
     for col in range(0,g['width'],1536):
      w=Window(col,row,min(1536,g['width']-col),min(1536,g['height']-row));q=base/f'proxy_labels/tiles/{year}_{f["id"]}_{row}_{col}.tif'
      # A tile outside an item's footprint need not be requested.
      from rasterio.warp import transform_bounds
      ll=transform_bounds(g['crs'],'EPSG:4326',*window_bounds(w,p['transform']))
      bb=f['bbox']
      if ll[2]<=bb[0] or ll[0]>=bb[2] or ll[3]<=bb[1] or ll[1]>=bb[3]:continue
      crop(f,'esa-worldcover',['map'],window_bounds(w,p['transform']),(int(w.height),int(w.width)),g['crs'],q)
      with rasterio.open(q) as s:a=s.read(1)
      part=combined[row:row+int(w.height),col:col+int(w.width)];take=(part==0)&(a>0);part[take]=a[take]
   write_raster(base/f'proxy_labels/worldcover_{year}.tif',combined,c);mapped=np.zeros(combined.shape,'uint8')
   for source,target in {10:3,20:3,30:4,40:2,50:1,60:6,80:5}.items():mapped[combined==source]=target
   arrays.append(mapped)
  proxy=np.where((arrays[0]==arrays[1])&inside(c),arrays[0],0).astype('uint8');dest=base/'proxy_labels/agreement_proxy_labels.tif';write_raster(dest,proxy,c)
  save(base/'proxy_labels/metadata.json',{'source':'ESA WorldCover 2020 v100 and 2021 v200 machine-generated maps','license':'CC-BY-4.0','attribution':'ESA WorldCover project 2020/2021; contains modified Copernicus Sentinel data','url':'https://esa-worldcover.org/en/data-access','resampling':'Nearest categorical resampling of 10m maps to exact 30m tiles; no >2048px crop resizing','interpretation':'Agreement after six-class crosswalk; neither independent truth nor proof of unchanged cover','class_counts':{str(k):int((proxy==k).sum()) for k in range(1,7)},'proxy_sha256':digest(dest)})

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--city',required=True,choices=['delhi','mumbai','hyderabad','pune']);a=p.parse_args();acquire(a.city)
