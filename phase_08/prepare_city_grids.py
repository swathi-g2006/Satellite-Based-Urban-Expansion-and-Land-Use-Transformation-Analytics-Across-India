"""Prepare per-city grid specs; do not run or authorize imagery processing."""
import sys,json,math,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
from rasterio.warp import transform_bounds
from rasterio.features import bounds
registry=json.loads((HERE/'pilot_registry.json').read_text());out=HERE/'city_configs';out.mkdir(exist_ok=True)
for city in registry['cities']:
 p=ROOT/city['aoi_file'];actual=hashlib.sha256(p.read_bytes()).hexdigest()
 if actual!=city['aoi_sha256']:raise ValueError('Boundary changed for '+city['city_id'])
 geo=json.loads(p.read_text());items=[x['geometry'] for x in geo['features']];boxes=[bounds(g) for g in items];bbox=[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)];lon=(bbox[0]+bbox[2])/2;lat=(bbox[1]+bbox[3])/2;zone=max(1,min(60,math.floor((lon+180)/6)+1));crs=f'EPSG:{32600+zone if lat>=0 else 32700+zone}';box=transform_bounds('EPSG:4326',crs,*bbox,densify_pts=41);left,bottom=math.floor(box[0]/30)*30,math.floor(box[1]/30)*30;right,top=math.ceil(box[2]/30)*30,math.ceil(box[3]/30)*30
 grid={'crs':crs,'resolution_m':30,'bounds':[left,bottom,right,top],'width':int((right-left)/30),'height':int((top-bottom)/30)}
 if city['city_id']=='bengaluru':
  baseline=json.loads((ROOT/'phase_02/pixel_coverage_results.json').read_text())['grid']
  if grid!=baseline:raise ValueError('Prepared pilot grid differs from frozen baseline')
 config={'city_id':city['city_id'],'aoi_file':city['aoi_file'],'aoi_sha256':actual,'bbox_crs84':bbox,'grid':grid,'epochs':city['epochs'],'season':city['season'],'status':'frozen_pilot_grid_reproduced' if city['city_id']=='bengaluru' else 'prepared_grid_requires_city_acceptance','processing_authorized':False,'note':'Configuration artifact only. Existing pilot processing scripts require explicit AOI/grid parameterization before use for another city.'};(out/(city['city_id']+'.json')).write_text(json.dumps(config,indent=2)+'\n');print(city['name'],crs,grid['width'],grid['height'])
