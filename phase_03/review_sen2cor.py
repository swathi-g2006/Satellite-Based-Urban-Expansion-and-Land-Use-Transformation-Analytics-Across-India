"""Report actual raster and seasonal cross-sensor agreement; never auto-approve."""
import sys,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'.runtime/geospatial'))
import rasterio,numpy as np
report=[]
for y in [2025,2026]:
 out=R/'outputs_sen2cor'/str(y);p=out/'provenance.json'
 if not p.exists():report.append({'year':y,'status':'candidate_missing'});continue
 meta=json.loads(p.read_text());record={'year':y,'coverage_pct':meta['coverage_pct'],'coverage_gate_pass':meta['coverage_gate_pass'],'provenance_matches_manifest':meta['manifest_sha256']==hashlib.sha256((R/f'manifest_sen2cor_{y}.json').read_bytes()).hexdigest(),'bands':[]}
 with rasterio.open(out/'surface_reflectance.tif') as s,rasterio.open(R/f'outputs/{y}/surface_reflectance.tif') as l:
  record['aligned_with_landsat']=s.crs==l.crs and s.transform==l.transform and s.shape==l.shape
  for b in range(1,7):
   sv=[];lv=[];finite=True;valid_count=0;outside=0
   for _,w in s.block_windows(1):
    a=s.read(b,window=w,masked=True);v=a.compressed();finite&=bool(np.isfinite(v).all());valid_count+=v.size;outside+=int(((v<-.1)|(v>1)).sum())
    other=l.read(b,window=w,masked=True);ok=~(np.ma.getmaskarray(a)|np.ma.getmaskarray(other));ok&=np.isfinite(a.data)&np.isfinite(other.data)
    # Fixed systematic subsample for bounded report memory.
    sample=np.zeros(ok.shape,bool);sample[::5,::5]=True;ok&=sample
    sv.extend(a.data[ok]);lv.extend(other.data[ok])
   a=np.asarray(sv);z=np.asarray(lv);delta=a-z
   record['bands'].append({'name':s.descriptions[b-1],'valid_count':int(valid_count),'finite':finite,'outside_minus_point1_to_1_fraction':outside/max(valid_count,1),'common_systematic_samples':len(a),'median_difference_s2_minus_landsat':float(np.median(delta)) if len(a) else None,'median_absolute_difference':float(np.median(np.abs(delta))) if len(a) else None,'p95_absolute_difference':float(np.percentile(np.abs(delta),95)) if len(a) else None})
 record['interpretation']='Seasonal composite comparison is diagnostic, not near-simultaneous calibration. Different selected dates, spatial sampling, band responses and atmospheric processing can explain differences. No harmonization fitted; no independent accuracy claim.'
 record['status']='review_required';report.append(record)
 print(y,'quality comparison recorded',flush=True)
(R/'sen2cor_cross_sensor_review.json').write_text(json.dumps(report,indent=2)+'\n')
