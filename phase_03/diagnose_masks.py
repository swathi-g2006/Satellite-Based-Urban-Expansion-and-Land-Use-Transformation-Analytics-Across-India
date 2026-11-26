import sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'.runtime/geospatial'));sys.path.insert(0,str(R/'phase_03'))
import numpy as np,rasterio
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from preprocess import BANDS
G=json.loads((R/'phase_02/pixel_coverage_results.json').read_text())['grid']
target=dict(crs=G['crs'],transform=from_origin(G['bounds'][0],G['bounds'][3],30,30),width=G['width'],height=G['height'])
geom=json.loads((R/'phase_01/bengaluru_study_aoi_v1.geojson').read_text())['features'][0]['geometry']
inside=geometry_mask([transform_geom('EPSG:4326',G['crs'],geom)],(G['height'],G['width']),target['transform'],invert=True)
report=[]
for year in [2015,2020,2025,2026]:
 counts={k:np.zeros(inside.shape,dtype='uint16') for k in ['cloud','saturation','spectral','aerosol']};scenes=[]
 for s in json.loads((R/f'phase_03/manifest_{year}.json').read_text())['scenes']:
  def read(k):
   with rasterio.open(R/s['files'][k]) as src:
    with WarpedVRT(src,**target,nodata=65535 if k in ['qa_pixel','qa_radsat'] else src.nodata) as v:return v.read(1)
  q=read('qa_pixel');sat=read('qa_radsat');a=read('atmospheric')
  valid=((q&63)==0)&(q!=65535);counts['cloud']+=valid
  valid&=sat==0;counts['saturation']+=valid
  for b in BANDS:
   x=read(b);valid&=(x!=0)&(x!=65535)
  counts['spectral']+=valid
  high=((a>>6)&3)==3
  final=valid&((a&1)==0)&~high;counts['aerosol']+=final
  scenes.append({'id':s['source_id'],'spectral_valid_pixels':int((valid&inside).sum()),'aerosol_high_removed_pixels':int((valid&high&inside).sum()),'aerosol_fill_removed_pixels':int((valid&((a&1)!=0)&inside).sum())})
 item={'year':year,'coverage_at_least_three_pct':{k:float(100*((v>=3)&inside).sum()/inside.sum()) for k,v in counts.items()},'scenes':scenes};report.append(item);print(json.dumps({k:v for k,v in item.items() if k!='scenes'}),flush=True)
 (R/'phase_03/mask_diagnostics.json').write_text(json.dumps(report,indent=2)+'\n')
