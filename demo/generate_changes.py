"""Generate clearly provisional changes from actual demonstration predictions."""
import sys,json,subprocess
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'phase_05'));from change_analysis import digest
PAIRS=[(a,b) for i,a in enumerate([2010,2015,2020,2025,2026]) for b in [2010,2015,2020,2025,2026][i+1:]]
def epoch_day(record):
 days=sorted(date.fromisoformat(x).toordinal() for x in record['source_provenance']['observation_dates']);n=len(days)
 return date.fromordinal(days[n//2] if n%2 else (days[n//2-1]+days[n//2])//2).isoformat()
summary=[]
for a,b in PAIRS:
 roots=[ROOT/f'phase_04/demo_outputs/{y}' for y in [a,b]];records=[json.loads((r/'prediction_record.json').read_text()) for r in roots]
 for r,rec in zip(roots,records):
  if rec['status']!='provisional_demo_predictions_complete' or rec['output_sha256']['land_cover.tif']!=digest(r/'land_cover.tif'):raise ValueError('Incomplete or stale predicted map')
 approval={'approved_for_provisional_demo':True,'provisional':True,'approved_for_change_analysis':False,'authorization_basis':'User selected a working demonstration with clearly marked provisional results','before_epoch_date':epoch_day(records[0]),'after_epoch_date':epoch_day(records[1]),'epoch_date_method':'Median selected acquisition date; even-count midpoint rounded down to calendar day','before_sha256':digest(roots[0]/'land_cover.tif'),'after_sha256':digest(roots[1]/'land_cover.tif'),'aoi_sha256':digest(ROOT/'phase_01/bengaluru_study_aoi_v1.geojson'),'taxonomy_sha256':digest(ROOT/'phase_01/class_taxonomy.json'),'seasonal_compatibility_reviewed':False,'sensor_consistency_reviewed':False,'independent_validation':False,'model_sha256':records[0]['model_sha256']}
 ap=ROOT/f'demo/approvals/{a}_{b}.json';ap.parent.mkdir(exist_ok=True);ap.write_text(json.dumps(approval,indent=2)+'\n');out=ROOT/f'phase_05/demo_outputs/{a}_{b}'
 print('CHANGE ANALYSIS',a,b,flush=True)
 if not (out/'change_summary.json').exists() or json.loads((out/'change_summary.json').read_text()).get('approval')!=approval:
  subprocess.run([sys.executable,str(ROOT/'phase_05/change_analysis.py'),'--provisional-demo','--before',str(roots[0]/'land_cover.tif'),'--after',str(roots[1]/'land_cover.tif'),'--aoi',str(ROOT/'phase_01/bengaluru_study_aoi_v1.geojson'),'--approval',str(ap),'--output',str(out)],check=True,stdout=subprocess.DEVNULL)
 result=json.loads((out/'change_summary.json').read_text());summary.append({'pair':f'{a}_{b}','summary':result});print(a,b,'gain',result['built_up_gain_km2'],'loss',result['built_up_loss_km2'],'net',result['built_up_net_change_km2'],flush=True)
(ROOT/'demo/change_results.json').write_text(json.dumps({'status':'provisional_demonstration_only','comparisons':summary,'independent_ground_truth_accuracy':None},indent=2)+'\n')
