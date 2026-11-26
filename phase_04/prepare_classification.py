"""Prepare Phase 4 classification inputs and report evidence-based readiness."""
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'phase_04'
def main():
 taxonomy=json.loads((ROOT/'phase_01/class_taxonomy.json').read_text())
 plan=json.loads((ROOT/'phase_02/reference_label_plan.json').read_text())
 labels=OUT/'reference_labels.csv'
 if not labels.exists():
  with labels.open('w',newline='') as f: csv.writer(f).writerow(plan['required_fields'])
 config={'pilot':'Bengaluru','epochs':[2010,2015,2020,2025,2026],
 'classes':taxonomy['classes'],'nodata_code':0,
 'features':['blue','green','red','nir08','swir16','swir22','NDVI','NDBI','MNDWI'],
 'candidate_model':{'algorithm':'RandomForestClassifier','n_estimators':300,'class_weight':'balanced_subsample','random_state':42,'n_jobs':-1},
 'split_policy':'Separate spatial blocks for training, tuning and independent evaluation; retain block identifiers and prohibit overlap across splits.',
 'label_policy':'Only dated, evidenced, adjudicated labels; public land-cover products are supporting evidence and must not be treated as independent truth.',
 'prediction_outputs':['land_cover.tif','maximum_class_probability.tif','quality_flags.tif'],
 'uncertainty_policy':'Keep predicted class and separate uncertainty flag; calibrate probability threshold using tuning data only.',
 'release_requirements':['Accepted full-season composite provenance for every epoch','Dated training and tuning labels with spatial separation','Independent weighted accuracy assessment with uncertainty intervals','Cross-sensor harmonization assessment']}
 (OUT/'classification_config.json').write_text(json.dumps(config,indent=2)+'\n')
 epochs=[]
 for year in config['epochs']:
  ap=ROOT/f'phase_03/technical_acceptance/bengaluru_{year}.json'
  technical=json.loads(ap.read_text()) if ap.exists() else {}
  source=technical.get('source','outputs');base=ROOT/f'phase_03/{source}/{year}';p=base/'provenance.json'
  meta=json.loads(p.read_text()) if p.exists() else {}
  prepared=technical.get('approved_for_classification') is True and p.exists() and technical.get('provenance_sha256')==hashlib.sha256(p.read_bytes()).hexdigest()
  epochs.append({'year':year,'source':source,'coverage_pct':technical.get('coverage_all_nine_features_pct',meta.get('coverage_pct')),'technical_input_prepared':prepared,'independent_scientific_acceptance':False,'approval_file':str(ap.relative_to(ROOT)) if ap.exists() else None})
 with labels.open(newline='') as f: rows=list(csv.DictReader(f))
 previous=json.loads((OUT/'progress.json').read_text()) if (OUT/'progress.json').exists() else {}
 report={'phase':4,'status':'classification_pipeline_implemented_labels_missing' if not rows else 'classification_pipeline_implemented_labels_require_validation','pilot':'Bengaluru',
 'completed':list(dict.fromkeys(previous.get('completed',[])+['Classification feature and model specification','Reference label CSV template','Repeatable input readiness check','Technical source approvals linked to measured coverage'])),
 'epochs':epochs,'reference_rows':len(rows),
 'ready_to_train':False,
 'remaining':['Acquire and review enough dated reference labels for each epoch and class','Validate spatial training/tuning/evaluation separation','Train per-epoch classifiers using prepared technical inputs','Generate candidate class maps and independently assess accuracy','Resolve scientific sensor/seasonal acceptance before change release'],
 'note':'No model trained, predictions generated or accuracy claimed. Nonempty label files still require evidence and split validation.'}
 (OUT/'progress.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
