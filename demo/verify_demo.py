"""Check the real demonstration outputs, not scientific accuracy."""
import sys,json,csv,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'.runtime/geospatial'))
import numpy as np,rasterio

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
training=json.loads((R/'demo/models/training_and_proxy_evaluation.json').read_text());assert training['model_sha256']==digest(R/'demo/models/baseline_2020_random_forest.joblib');assert training['independent_ground_truth_accuracy'] is None
blocks={'training':set(),'heldout_proxy_evaluation':set()}
with (R/'demo/models/proxy_sample_locations.csv').open(newline='') as f:
 for row in csv.DictReader(f):blocks[row['split']].add((int(row['grid_row'])//32,int(row['grid_col'])//32))
for r,c in blocks['training']:
 assert not any((r+dr,c+dc) in blocks['heldout_proxy_evaluation'] for dr in [-1,0,1] for dc in [-1,0,1])
classes={};grid=None;epoch=[]
for y in [2010,2015,2020,2025,2026]:
 base=R/f'phase_04/demo_outputs/{y}';record=json.loads((base/'prediction_record.json').read_text());assert record['status']=='provisional_demo_predictions_complete' and record['provisional'] and not record['independent_validation'];assert record['model_sha256']==training['model_sha256']
 for name,h in record['output_sha256'].items():assert digest(base/name)==h
 with rasterio.open(base/'land_cover.tif') as s:
  g=(str(s.crs),tuple(s.transform),s.shape);grid=grid or g;assert grid==g;a=s.read(1);assert set(np.unique(a)).issubset(set(range(7)))
 with rasterio.open(base/'maximum_class_probability.tif') as s:p=s.read(1)
 with rasterio.open(base/'quality_flags.tif') as s:q=s.read(1)
 valid=a>0;assert np.all(np.isfinite(p[valid])) and np.all((p[valid]>=0)&(p[valid]<=1));assert np.all(p[~valid]==-9999) and np.all(q[~valid]==255) and np.all((q[valid]&1)==1);assert int(valid.sum())==record['valid_pixels'];classes[y]=a;epoch.append({'year':y,'coverage_pct':record['classification_coverage_pct'],'checks_passed':True})
checks=[]
for a,b in [(a,b) for i,a in enumerate([2010,2015,2020,2025,2026]) for b in [2010,2015,2020,2025,2026][i+1:]]:
 base=R/f'phase_05/demo_outputs/{a}_{b}';s=json.loads((base/'change_summary.json').read_text());assert s['provisional_demo'] and not s['headline_release_eligible'] and not s['independent_validation'];assert s['approval']['approved_for_change_analysis'] is False;assert s['pair_coverage_gate_pass'];m=np.asarray(s['transition_matrix_km2']);assert m.shape==(6,6) and np.all(np.isfinite(m)) and np.all(m>=0);assert np.isclose(m.sum(),s['common_valid_area_km2']);assert np.isclose(s['built_up_gain_km2']-s['built_up_loss_km2'],s['built_up_net_change_km2']);assert np.isclose(m[:,0].sum()-m[0,:].sum(),s['built_up_net_change_km2'])
 before,after=classes[a],classes[b];valid=(before>0)&(after>0);expected=np.zeros(before.shape,'uint8');expected[valid]=(before[valid]-1)*6+after[valid]
 with rasterio.open(base/'transitions.tif') as src:assert np.array_equal(src.read(1),expected)
 assert s['approval']['before_sha256']==digest(R/f'phase_04/demo_outputs/{a}/land_cover.tif') and s['approval']['after_sha256']==digest(R/f'phase_04/demo_outputs/{b}/land_cover.tif');checks.append({'pair':[a,b],'common_coverage_pct':s['pair_coverage_pct'],'checks_passed':True})
report={'status':'working_provisional_demonstration_verified','spatial_proxy_split_buffer_pass':True,'epochs':epoch,'comparisons':checks,'sample_proxy_agreement':training['sample_proxy_agreement'],'stratum_weighted_proxy_agreement':training['stratum_weighted_holdout_proxy_agreement'],'independent_ground_truth_accuracy_established':False,'scientific_release_approved':False};(R/'demo/verification_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
