"""Scientific-gate fixtures and a real blocked-package regression check."""
import sys,copy,json,subprocess
from pathlib import Path
sys.path.insert(0,'phase_07');from release_readiness import quality
m=[[90 if i==j else 2 for j in range(6)] for i in range(6)]
r={'weighted_confusion_matrix':m,'metrics':{n:{'value':.9,'ci95':[.85,.95]} for n in ['overall_accuracy','built_up_precision','built_up_recall']},'class_metrics':{str(c):{n:{'value':.9,'ci95':[.85,.95]} for n in ['precision','recall']} for c in range(1,7)},'sampling_method':'stratified_probability_sample','evaluation_split':'independent','sample_count':600,'reviewer_id':'fixture-reviewer','analyst_id':'fixture-analyst','review_decision':'approved','confidence_interval_method':'design_based'}
assert quality(r,'classification')==[],quality(r,'classification')
bad=copy.deepcopy(r);bad['metrics']['overall_accuracy']['value']=.99;assert any('differs' in e for e in quality(bad,'classification'))
bad=copy.deepcopy(r);bad['reviewer_id']=bad['analyst_id'];assert any('Independent approved review' in e for e in quality(bad,'classification'))
bad=copy.deepcopy(r);bad['weighted_confusion_matrix'][0][0]=float('nan');assert quality(bad,'classification')
gain={'weighted_confusion_matrix':[[90,10],[15,85]],'metrics':{'gain_precision':{'value':85/95,'ci95':[.8,.95]},'gain_recall':{'value':.85,'ci95':[.75,.93]}},'sampling_method':'stratified_probability_sample','evaluation_split':'independent','sample_count':200,'reviewer_id':'fixture-reviewer','analyst_id':'fixture-analyst','review_decision':'approved','confidence_interval_method':'stratified_bootstrap'}
assert quality(gain,'gain')==[],quality(gain,'gain')
bad=copy.deepcopy(gain);bad['weighted_confusion_matrix']=[[90,10],[30,70]];bad['metrics']['gain_precision']={'value':70/80,'ci95':[.8,.95]};bad['metrics']['gain_recall']={'value':.7,'ci95':[.6,.8]};assert any('below required' in e for e in quality(bad,'gain'))
target=Path('phase_07/releases/fixture_blocked_release.zip');assert not target.exists()
run=subprocess.run([sys.executable,'phase_07/release_readiness.py','--package','--release-id','fixture_blocked_release'],capture_output=True,text=True);assert run.returncode!=0 and not target.exists()
print('PASS: matrix consistency, independent reviewer, NaN rejection, gain threshold and failed-gate packaging block.')
