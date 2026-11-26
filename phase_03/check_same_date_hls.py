"""Exact acquisition-date union of Landsat validity and HLS Fmask eligibility."""
import sys,json
from pathlib import Path
R=Path(__file__).resolve().parent;W=R.parent;sys.path.insert(0,str(W/'.runtime/geospatial'));sys.path.insert(0,str(R))
import numpy as np,rasterio
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from preprocess import BANDS,mask
G=json.loads((W/'phase_02/pixel_coverage_results.json').read_text())['grid'];target=dict(crs=G['crs'],transform=from_origin(G['bounds'][0],G['bounds'][3],30,30),width=G['width'],height=G['height'])
report=[]
for y in [2025,2026]:
 with rasterio.open(R/f'outputs/{y}/valid_observation_count.tif') as src:n=src.read(1)
 inside=n!=65535;n=n.astype('uint32');n[~inside]=0
 scenes=json.loads((R/f'manifest_{y}.json').read_text())['scenes'];old_dates={s['date'] for s in scenes};daily={}
 for f in json.loads((R/f'hls_s30_{y}.json').read_text())['features']:
  with rasterio.open(R/'hls_staged'/f['id']/'Fmask.tif') as src:a=src.read(1)
  v=(a!=255)&((a&31)==0)&(((a>>6)&3)!=3);d=f['properties']['datetime'][:10]
  if d not in daily:daily[d]=v
  else:daily[d]|=v
 additions=[]
 for d,hls in daily.items():
  land=np.zeros(inside.shape,dtype=bool)
  if d in old_dates:
   for s in [s for s in scenes if s['date']==d]:
    def read(k):
     with rasterio.open(W/s['files'][k]) as src:
      with WarpedVRT(src,**target,src_nodata=src.nodata,nodata=65535 if k in ['qa_pixel','qa_radsat'] else (0 if k in BANDS else -9999)) as v:return v.read(1)
    q=read('qa_pixel');sat=read('qa_radsat');a=read('atmospheric');valid=mask(q,sat,s['platform'],a)&(q!=65535)&(sat!=65535)&(a!=-9999)
    for b in BANDS:
     raw=read(b);valid&=(raw!=0)&(raw!=65535)
    land|=valid
  add=hls&~land;n+=add
  additions.append({'date':d,'same_date_as_landsat':d in old_dates,'additional_pixel_observations':int((add&inside).sum())})
 result={'year':y,'combined_quality_coverage_upper_bound_pct':float(100*((n>=3)&inside).sum()/inside.sum()),'coverage_gate_possible':bool(((n>=3)&inside).sum()/inside.sum()>=.9),'date_additions':additions,'method':'Existing Landsat six-band validity count plus HLS Fmask eligibility only where that date has no valid Landsat pixel; overlapping HLS tiles unioned by date.','limitation':'Upper bound: HLS reflectance nodata and cross-sensor consistency have not been checked.'};report.append(result);print(json.dumps({k:v for k,v in result.items() if k!='date_additions'}),flush=True)
 (R/'same_date_hls_assessment.json').write_text(json.dumps(report,indent=2)+'\n')
