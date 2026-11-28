"""Verify city output integrity and pixel/accounting invariants on real results."""
from common import *
import argparse,csv
def verify(city,years=None,partial=False):
 years=YEARS if years is None else years
 if not partial and list(years)!=YEARS:raise ValueError("Partial epochs require explicit partial verification")
 c=config(city);base=ROOT/f'demo/expansion/{city}';model=read(base/'models/training_and_proxy_evaluation.json');assert digest(base/'models/baseline_2020_random_forest.joblib')==model['model_sha256'];assert model['independent_ground_truth_accuracy'] is None
 rows=list(csv.DictReader((base/'models/proxy_sample_locations.csv').open()));train={(int(r['grid_row'])//32,int(r['grid_col'])//32) for r in rows if r['split']=='training'};test={(int(r['grid_row'])//32,int(r['grid_col'])//32) for r in rows if r['split']=='heldout_proxy_evaluation'}
 assert not any((r+dr,col+dc) in test for r,col in train for dr in (-1,0,1) for dc in (-1,0,1));aoi=inside(c);maps={};epochs=[];p=profile(c)
 for year in years:
  folder=base/f'classifications/{year}';rec=read(folder/'prediction_record.json');assert rec['status']=='provisional_demo_predictions_complete' and rec['independent_validation'] is False and rec['model_sha256']==model['model_sha256']
  assert all(int(day[:4])==year and 1<=int(day[5:7])<=5 for day in rec['source_provenance']['observation_dates'])
  for n,h in rec['output_sha256'].items():assert digest(folder/n)==h
  for n,h in rec['source_provenance']['output_sha256'].items():assert digest(base/f'imagery/{year}'/n)==h
  for n,h in rec['feature_sha256'].items():assert digest(base/f'imagery/{year}'/n)==h
  with rasterio.open(folder/'land_cover.tif') as s:
   assert s.shape==aoi.shape and s.transform==p['transform'] and str(s.crs)==p['crs'];cl=s.read(1)
  with rasterio.open(folder/'maximum_class_probability.tif') as s:prob=s.read(1)
  with rasterio.open(folder/'quality_flags.tif') as s:flag=s.read(1)
  assert set(np.unique(cl)).issubset(set(range(7))) and not cl[~aoi].any();valid=cl>0;assert np.all((prob[valid]>=0)&(prob[valid]<=1));assert np.all(prob[~valid]==-9999);
  with rasterio.open(base/f'imagery/{year}/haze_affected.tif') as src:haze=src.read(1)
  assert np.array_equal((flag[valid]&8)>0,haze[valid]==1);
  with rasterio.open(base/f'imagery/{year}/valid_observation_count.tif') as src:observations=src.read(1)
  assert np.all(observations[valid]>=3) and np.all(observations[aoi]<=len(rec['source_provenance']['observation_dates'])) and np.all(observations[~aoi]==65535);
  assert np.all(flag[~valid]==255);assert set(np.unique(flag[valid])).issubset({1,3,5,7,9,11,13,15});assert np.array_equal((flag[valid]&2)>0,prob[valid]<.55);assert int(valid.sum())==rec['valid_pixels'];coverage=100*int(valid.sum())/int(aoi.sum());assert abs(coverage-rec['classification_coverage_pct'])<1e-8;assert coverage>0;maps[year]=cl;epochs.append({'year':year,'coverage_pct':coverage,'checks_passed':True,'coverage_gate_pass':coverage>=90})
 comparisons=[]
 for a,b in PAIRS:
  if partial and (a not in years or b not in years):continue
  folder=base/f'changes/{a}_{b}';s=read(folder/'change_summary.json');assert s['provisional_demo'] is True and s['headline_release_eligible'] is False and s['independent_validation'] is False
  assert s['pair_coverage_gate_pass']==bool(s['pair_coverage_pct']>=90)
  assert s['approval']['before_sha256']==digest(base/f'classifications/{a}/land_cover.tif') and s['approval']['after_sha256']==digest(base/f'classifications/{b}/land_cover.tif')
  with rasterio.open(folder/'transitions.tif') as src:tr=src.read(1)
  ok=(maps[a]>0)&(maps[b]>0)&aoi;expected=np.zeros(aoi.shape,'uint8');expected[ok]=(maps[a][ok]-1)*6+maps[b][ok];assert np.array_equal(tr,expected)
  matrix=np.array(s['transition_matrix_km2']);assert np.all(matrix>=0) and np.isfinite(matrix).all();assert np.isclose(matrix.sum(),s['common_valid_area_km2']);gain=matrix[1:,0].sum();loss=matrix[0,1:].sum();assert np.isclose(gain,s['built_up_gain_km2']) and np.isclose(loss,s['built_up_loss_km2']);assert np.isclose(gain-loss,s['built_up_net_change_km2']);assert abs(s['pair_coverage_pct']-100*int(ok.sum())/int(aoi.sum()))<.05
  with (folder/'transition_matrix_km2.csv').open() as f:csvrows=list(csv.reader(f));assert np.allclose(np.array([r[1:] for r in csvrows[1:]],float),matrix)
  comparisons.append({'pair':[a,b],'common_coverage_pct':s['pair_coverage_pct'],'coverage_gate_pass':s['pair_coverage_gate_pass'],'exact_transition_pixels_verified':True,'area_accounting_pass':True})
 status='working_provisional_demonstration_verified' if all(r['coverage_gate_pass'] for r in comparisons) else 'provisional_outputs_verified_with_low_pair_coverage'
 result={'city':city,'status':status,'epochs':epochs,'comparisons':comparisons,'spatial_proxy_split_buffer_pass':True,'sample_proxy_agreement':model['sample_proxy_agreement'],'stratum_weighted_proxy_agreement':model['stratum_weighted_holdout_proxy_agreement'],'independent_ground_truth_accuracy_established':False,'scientific_release_approved':False};result['expected_epoch_count']=len(YEARS);result['complete_city']=not partial
 if partial:result['status']='partial_outputs_integrity_verified'
 save(base/('partial_verification_report.json' if partial else 'verification_report.json'),result);print(json.dumps(result),flush=True);return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--city',required=True);a=p.parse_args();verify(a.city)
