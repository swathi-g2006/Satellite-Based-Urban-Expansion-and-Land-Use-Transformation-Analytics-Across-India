"""Common-footprint class transitions with geodesic pixel areas."""
import sys,json,argparse,hashlib,csv
from contextlib import nullcontext
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np,rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from pyproj import Transformer,Geod

def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as src:
  for block in iter(lambda:src.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def summarize(matrix,years):
 m=np.asarray(matrix,dtype='float64')
 if m.shape!=(6,6) or not np.isfinite(m).all() or (m<0).any() or years<=0:raise ValueError('Invalid matrix or epoch interval')
 initial=float(m[0,:].sum());final=float(m[:,0].sum());gain=float(m[1:,0].sum());loss=float(m[0,1:].sum());net=gain-loss
 if not np.isclose(final-initial,net,rtol=1e-10,atol=1e-8):raise ValueError('Built-up accounting does not balance')
 return {'common_valid_area_km2':float(m.sum()),'initial_class_area_km2':m.sum(axis=1).tolist(),'final_class_area_km2':m.sum(axis=0).tolist(),'built_up_initial_km2':initial,'built_up_final_km2':final,'built_up_gain_km2':gain,'built_up_loss_km2':loss,'built_up_net_change_km2':net,'interval_years':years,'net_change_km2_per_year':net/years,'net_growth_pct':100*net/initial if initial>0 else None,'compound_annual_growth_pct':100*((final/initial)**(1/years)-1) if initial>0 else None}

def pixel_areas(src,window):
 # Geodesic area of every raster-cell quadrilateral, not projected 900 m2.
 h,w=int(window.height),int(window.width);rr,cc=np.indices((h,w));rr+=int(window.row_off);cc+=int(window.col_off)
 tx=Transformer.from_crs(src.crs,'EPSG:4326',always_xy=True);corners=[]
 for dc,dr in [(0,0),(1,0),(1,1),(0,1)]:
  x=src.transform.a*(cc+dc)+src.transform.b*(rr+dr)+src.transform.c;y=src.transform.d*(cc+dc)+src.transform.e*(rr+dr)+src.transform.f;corners.append(tx.transform(x,y))
 lon=np.stack([c[0] for c in corners],axis=-1).reshape(-1,4);lat=np.stack([c[1] for c in corners],axis=-1).reshape(-1,4);geod=Geod(ellps='WGS84')
 return np.array([abs(geod.polygon_area_perimeter(x,y)[0]) for x,y in zip(lon,lat)]).reshape(h,w)/1e6

def demo_area_cache(src):
 # Reuse exact geodesic calculations for repeated comparisons on the same grid.
 import inspect,os
 identity={'crs':src.crs.to_wkt(),'transform':list(src.transform),'width':src.width,'height':src.height,'method_sha256':hashlib.sha256(inspect.getsource(pixel_areas).encode()).hexdigest()}
 key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest();folder=ROOT/'demo/expansion/area_cache';folder.mkdir(parents=True,exist_ok=True);path=folder/(key+'.tif');record=path.with_suffix('.json')
 if path.exists() and record.exists():
  metadata=json.loads(record.read_text())
  if metadata.get('identity')==identity and metadata.get('sha256')==digest(path):return path
 temporary=folder/(key+'.'+str(os.getpid())+'.partial.tif');profile=src.profile.copy();profile.update(count=1,dtype='float64',nodata=None,compress='deflate')
 with rasterio.open(temporary,'w',**profile) as dst:
  for _,window in src.block_windows(1):dst.write(pixel_areas(src,window),1,window=window)
 temporary.replace(path);data={'identity':identity,'sha256':digest(path)};temp_record=record.with_suffix('.partial.json');temp_record.write_text(json.dumps(data));temp_record.replace(record);return path

def main():
 p=argparse.ArgumentParser();p.add_argument('--provisional-demo',action='store_true');p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--aoi',type=Path,required=True);p.add_argument('--approval',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 approval=json.loads(a.approval.read_text())
 if a.provisional_demo:
  if approval.get('approved_for_provisional_demo') is not True or approval.get('provisional') is not True:raise ValueError('Explicit provisional demonstration authorization required')
 elif approval.get('approved_for_change_analysis') is not True:raise ValueError('Classification pair is not approved')
 for key,path in [('before_sha256',a.before),('after_sha256',a.after),('aoi_sha256',a.aoi),('taxonomy_sha256',ROOT/'phase_01/class_taxonomy.json')]:
  if approval.get(key)!=digest(path):raise ValueError('Approval does not match '+key)
 if not a.provisional_demo and (approval.get('seasonal_compatibility_reviewed') is not True or approval.get('sensor_consistency_reviewed') is not True):raise ValueError('Season and sensor consistency reviews required')
 start=date.fromisoformat(approval['before_epoch_date']);end=date.fromisoformat(approval['after_epoch_date']);years=(end-start).days/365.2425
 if years<=0:raise ValueError('Epoch dates must be ordered')
 geo=json.loads(a.aoi.read_text());geometries=[f['geometry'] for f in geo['features']] if geo['type']=='FeatureCollection' else [geo['geometry']] if geo['type']=='Feature' else [geo]
 matrix=np.zeros((6,6));total_area=common_area=0.;a.output.mkdir(parents=True,exist_ok=True)
 with rasterio.open(a.before) as first,rasterio.open(a.after) as last:
  if first.crs is None or first.crs!=last.crs or first.transform!=last.transform or first.shape!=last.shape or first.count!=1 or last.count!=1:raise ValueError('Classification grids do not match')
  if not first.crs.is_projected or not np.allclose(first.res,(30,30)) or first.transform.b!=0 or first.transform.d!=0:raise ValueError('Required common projected 30 m grid missing')
  if not all(np.issubdtype(np.dtype(t),np.integer) for t in [first.dtypes[0],last.dtypes[0]]):raise ValueError('Classification codes must be stored as integers')
  shapes=[transform_geom('EPSG:4326',first.crs,g) for g in geometries]
  from rasterio.features import bounds
  for shape in shapes:
   left,bottom,right,top=bounds(shape)
   if left<first.bounds.left or bottom<first.bounds.bottom or right>first.bounds.right or top>first.bounds.top:raise ValueError('Raster grid must contain the whole AOI')
  profile=first.profile.copy();profile.update(dtype='uint8',nodata=0,compress='deflate')
  # Transition code = (initial class - 1) * 6 + final class, 1..36; zero = unavailable.
  temp=a.output/'transitions.partial.tif'
  area_path=demo_area_cache(first) if a.provisional_demo else None
  with rasterio.open(temp,'w',**profile) as dst,(rasterio.open(area_path) if area_path else nullcontext(None)) as cached_areas:
   for _,window in first.block_windows(1):
    x=first.read(1,window=window,masked=True);y=last.read(1,window=window,masked=True);inside=geometry_mask(shapes,x.shape,rasterio.windows.transform(window,first.transform),invert=True)
    for data in [x,y]:
     defined=inside&~np.ma.getmaskarray(data)&(data.data!=0)
     if ((data.data[defined]<1)|(data.data[defined]>6)).any():raise ValueError('Unknown taxonomy code')
    valid=inside&~np.ma.getmaskarray(x)&~np.ma.getmaskarray(y)&(x.data>=1)&(x.data<=6)&(y.data>=1)&(y.data<=6)
    areas=cached_areas.read(1,window=window) if cached_areas is not None else pixel_areas(first,window);total_area+=float(areas[inside].sum());common_area+=float(areas[valid].sum());code=np.zeros(x.shape,'uint8');code[valid]=(x.data[valid].astype('uint8')-1)*6+y.data[valid].astype('uint8');dst.write(code,1,window=window)
    matrix+=np.bincount((code[valid]-1).astype('int64'),weights=areas[valid],minlength=36).reshape(6,6)
  if total_area<=0:raise ValueError('AOI contains no raster pixel centers')
  if not np.isclose(matrix.sum(),common_area,rtol=1e-10,atol=1e-8):raise ValueError('Matrix area accounting mismatch')
  coverage=common_area/total_area;summary=summarize(matrix,years);summary.update(status='candidate_change_analysis' if coverage>=.9 else 'incomplete_low_coverage',pair_coverage_pct=100*coverage)
  summary.update({'provisional_demo':a.provisional_demo,'eligible_for_provisional_demo':bool(a.provisional_demo and coverage>=.9),'independent_validation':False,'area_estimate_type':'uncorrected_predicted_map_areas' if a.provisional_demo else 'candidate_mapped_areas','aoi_grid_area_km2':total_area,'pair_coverage_gate_pass':coverage>=.9,'headline_release_eligible':False,'transition_matrix_km2':matrix.tolist(),'area_method':'WGS84 geodesic cell quadrilateral areas; AOI pixel-center inclusion','classification_area_bias_correction':'Not performed; accuracy-adjusted areas and uncertainty intervals require independent probability reference sample','approval':approval})
  if a.provisional_demo:
   summary['status']='provisional_demo_change_analysis' if coverage>=.9 else 'incomplete_low_coverage_provisional_demo'
   summary['limitations']=['Predicted maps, not independently verified land-cover change','Training/evaluation use machine-generated WorldCover proxies','Temporal-transfer accuracy is not measured','Source sensor and seasonal differences can create apparent change','Area estimates are not corrected for classification error and have no independent confidence intervals','Annualization uses a representative acquisition-date proxy; composites mix dates']
  temp.replace(a.output/'transitions.tif')
 (a.output/'change_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
 with (a.output/'transition_matrix_km2.csv').open('w',newline='') as f:
  writer=csv.writer(f);writer.writerow(['initial_class/final_class',1,2,3,4,5,6]);writer.writerows([[i+1,*matrix[i]] for i in range(6)])
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
