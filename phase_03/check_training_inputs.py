"""Verify Bengaluru model-development inputs; do not grant scientific release acceptance."""
import sys,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;W=R.parent;sys.path.insert(0,str(W/'.runtime/geospatial'))
import numpy as np,rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from rasterio.transform import from_origin
G=json.loads((W/'phase_02/pixel_coverage_results.json').read_text())['grid'];expected_transform=from_origin(G['bounds'][0],G['bounds'][3],30,30);geometry=json.loads((W/'phase_01/bengaluru_study_aoi_v1.geojson').read_text())['features'][0]['geometry'];frozen_inside=geometry_mask([transform_geom('EPSG:4326',G['crs'],geometry)],(G['height'],G['width']),expected_transform,invert=True);results=[];masks={};out=R/'technical_acceptance';out.mkdir(exist_ok=True)
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
for y in [2010,2015,2020,2025,2026]:
 folder='outputs_sen2cor' if y in [2025,2026] else 'outputs';base=R/folder/str(y);meta=json.loads((base/'provenance.json').read_text());manifest=R/(f'manifest_sen2cor_{y}.json' if folder=='outputs_sen2cor' else f'manifest_{y}.json');checks=[];reference=None;all_valid=None;band_stats=[]
 with rasterio.open(base/'valid_observation_count.tif') as c:
  count=c.read(1);inside=frozen_inside;checks.append(c.shape==inside.shape and c.transform==expected_transform and str(c.crs)==G['crs']);checks.append(bool(np.array_equal(count==65535,~inside)));checks.append(bool(np.all(count[inside]<=len(set(meta['observation_dates'])))))
 for name,expected in [('surface_reflectance.tif',6),('spectral_indices.tif',3)]:
  path=base/name
  with rasterio.open(path) as s:
   grid=(str(s.crs),tuple(s.transform),s.width,s.height)
   if reference is None:reference=grid
   checks.append(s.count==expected and grid==reference and s.transform==expected_transform and s.width==G['width'] and s.height==G['height'] and str(s.crs)==G['crs'])
   for b in range(1,s.count+1):
    a=s.read(b,masked=True);valid=~np.ma.getmaskarray(a)&np.isfinite(a.data);all_valid=valid if all_valid is None else all_valid&valid;checks.append(bool(np.isfinite(a.compressed()).all()));v=a.compressed();sample=v[::20]
    band_stats.append({'file':name,'band':s.descriptions[b-1],'finite':bool(np.isfinite(v).all()),'minimum':float(v.min()) if v.size else None,'maximum':float(v.max()) if v.size else None,'sample_p01':float(np.percentile(sample,1)) if v.size else None,'sample_p99':float(np.percentile(sample,99)) if v.size else None})
 valid=inside&(count>=3)&all_valid;masks[y]=(inside,valid);coverage=float(100*valid.sum()/inside.sum());bound=meta['manifest_sha256']==digest(manifest);passed=all(checks) and bound and coverage>=90
 report={'year':y,'source':folder,'coverage_all_nine_features_pct':coverage,'grid_and_finite_checks_pass':all(checks),'manifest_hash_matches':bound,'approved_for_classification':bool(passed),'approval_scope':'Exploratory per-epoch model development only; not independent scientific acceptance, seasonal acceptance or publication authorization','reviewer':'automated_file_coverage_and_integrity_checks','provenance_sha256':digest(base/'provenance.json'),'raster_sha256':{n:digest(base/n) for n in ['surface_reflectance.tif','spectral_indices.tif','valid_observation_count.tif']},'observation_dates':meta['observation_dates'],'months_represented':sorted({int(d[5:7]) for d in meta['observation_dates']}),'limitations_reviewed':['No reference-based classification accuracy established','Different sensors and sampling dates require evaluation through independently validated per-epoch classifiers before change release','Local cross-sensor calibration is diagnostic; correction not applied to these features'],'band_stats':band_stats};results.append(report);(out/f'bengaluru_{y}.json').write_text(json.dumps(report,indent=2)+'\n');print(y,'all-feature coverage',coverage,'development checks',passed,flush=True)
pairs=[]
for a,b in [(2010,2015),(2015,2020),(2020,2025),(2025,2026),(2010,2026)]:
 ia,va=masks[a];ib,vb=masks[b];coverage=float(100*(va&vb).sum()/(ia|ib).sum());pairs.append({'years':[a,b],'common_feature_coverage_pct':coverage,'coverage_gate_pass':coverage>=90})
summary={'status':'technical_model_inputs_prepared_scientific_acceptance_pending','epochs':[{'year':r['year'],'coverage_pct':r['coverage_all_nine_features_pct'],'technical_checks_pass':r['approved_for_classification']} for r in results],'pairs':pairs,'independent_validation_completed':False,'classification_models_trained':False};(R/'bengaluru_technical_acceptance.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
