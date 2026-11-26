"""Offline scientific release gates. This is not an identity/permission service."""
import sys,json,hashlib,math,argparse,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent
YEARS=[2010,2015,2020,2025,2026];PAIRS=[(2010,2015),(2015,2020),(2020,2025),(2025,2026),(2010,2026)]
def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def finite(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def quality(report,kind):
 errors=[];size=6 if kind=='classification' else 2;m=report.get('weighted_confusion_matrix',[])
 if not isinstance(m,list) or len(m)!=size or any(not isinstance(row,list) or len(row)!=size for row in m):return ['Weighted confusion matrix has wrong shape']
 if any(not finite(v) or v<0 for row in m for v in row):return ['Confusion matrix values must be finite and nonnegative']
 total=sum(map(sum,m))
 if total<=0:return ['Confusion matrix is empty']
 def ratio(a,b):return a/b if b>0 else None
 if kind=='classification':
  expected={'overall_accuracy':sum(m[i][i] for i in range(size))/total,'built_up_precision':ratio(m[0][0],sum(row[0] for row in m)),'built_up_recall':ratio(m[0][0],sum(m[0]))};threshold=.85
 else:expected={'gain_precision':ratio(m[1][1],sum(row[1] for row in m)),'gain_recall':ratio(m[1][1],sum(m[1]))};threshold=.8
 metrics=report.get('metrics',{})
 for name,value in expected.items():
  item=metrics.get(name,{})
  if value is None:errors.append(name+': undefined denominator');continue
  if value<threshold:errors.append(name+': below required threshold')
  point=item.get('value');ci=item.get('ci95',[])
  if not finite(point) or not math.isclose(point,value,rel_tol=1e-6,abs_tol=1e-6):errors.append(name+': reported metric differs from confusion matrix')
  if not isinstance(ci,list) or len(ci)!=2 or not all(finite(x) and 0<=x<=1 for x in ci) or not ci[0]<=value<=ci[1]:errors.append(name+': valid 95% interval required')
 if report.get('sampling_method')!='stratified_probability_sample' or report.get('evaluation_split')!='independent':errors.append('Independent probability-sample assessment required')
 if not isinstance(report.get('sample_count'),int) or isinstance(report.get('sample_count'),bool) or report['sample_count']<=0:errors.append('Positive independent sample count required')
 if not report.get('reviewer_id') or report.get('reviewer_id')==report.get('analyst_id') or report.get('review_decision')!='approved':errors.append('Independent approved review required')
 if report.get('confidence_interval_method') not in ['design_based','stratified_bootstrap']:errors.append('Design-aware interval method required')
 if kind=='classification':
  per=report.get('class_metrics',{})
  for c in range(1,7):
   item=per.get(str(c),{})
   for name in ['precision','recall']:
    point=item.get(name,{}).get('value');ci=item.get(name,{}).get('ci95',[])
    expected_value=ratio(m[c-1][c-1],sum(row[c-1] for row in m)) if name=='precision' else ratio(m[c-1][c-1],sum(m[c-1]))
    if expected_value is None or not finite(point) or not math.isclose(point,expected_value,rel_tol=1e-6,abs_tol=1e-6):errors.append(f'Class {c} {name}: matrix-consistent metric required')
    if not isinstance(ci,list) or len(ci)!=2 or not all(finite(x) and 0<=x<=1 for x in ci) or not finite(point) or not ci[0]<=point<=ci[1]:errors.append(f'Class {c} {name}: valid interval required')
 return errors

def check_evidence(report,artifacts):
 errors=[]
 for name,path in artifacts.items():
  if report.get('artifact_sha256',{}).get(name)!=digest(path):errors.append('Validation does not bind artifact '+name)
 for key in ['sampling_design','independent_reference']:
  evidence=report.get(key,{})
  try:
   path=(ROOT/evidence['path']).resolve();path.relative_to(ROOT.resolve())
   if not path.is_file() or evidence.get('sha256')!=digest(path):errors.append(key+': evidence hash mismatch or missing file')
  except (KeyError,ValueError,TypeError):errors.append(key+': project-relative evidence file and hash required')
 if report.get('aoi_sha256')!=digest(ROOT/'phase_01/bengaluru_study_aoi_v1.geojson'):errors.append('Validation AOI differs from frozen AOI')
 if report.get('taxonomy_sha256')!=digest(ROOT/'phase_01/class_taxonomy.json'):errors.append('Validation taxonomy differs from frozen taxonomy')
 return errors

def readiness():
 checks=[];release_files={}
 def add(id,ok,reason):checks.append({'id':id,'pass':bool(ok),'detail':reason})
 for year in YEARS:
  root=ROOT/f'phase_04/outputs/{year}';required=[root/x for x in ['land_cover.tif','maximum_class_probability.tif','quality_flags.tif','training_record.json','model.joblib']];exists=all(p.is_file() for p in required);add(f'classification_files_{year}',exists,'Classification rasters and training provenance required')
  report_path=HERE/f'validation/bengaluru_{year}.json'
  if not exists:add(f'independent_quality_{year}',False,'Awaiting classified outputs and independent quality report');continue
  record=json.loads((root/'training_record.json').read_text());integrity=record.get('status')=='candidate_predictions_complete_accuracy_pending' and all(record.get('output_sha256',{}).get(p.name)==digest(p) for p in required[:3]);integrity=integrity and record.get('model_sha256')==digest(root/'model.joblib') and bool(record.get('runtime_versions'))
  add(f'classification_integrity_{year}',integrity,'Output hashes must match completed training record')
  if not report_path.exists():add(f'independent_quality_{year}',False,'Independent validation report missing');continue
  report=json.loads(report_path.read_text());errors=quality(report,'classification')+check_evidence(report,{p.name:p for p in required})
  if report.get('city')!='bengaluru' or report.get('epoch')!=year:errors.append('Validation scope does not match city and epoch')
  add(f'independent_quality_{year}',not errors,'; '.join(errors) if errors else 'Classification thresholds, intervals and evidence pass metadata checks')
  for p in required+[report_path]:release_files[p.relative_to(ROOT).as_posix()]=p
 for before,after in PAIRS:
  pair=f'{before}_{after}';root=ROOT/f'phase_05/outputs/{pair}';required=[root/x for x in ['transitions.tif','transition_matrix_km2.csv','change_summary.json']];exists=all(p.is_file() for p in required);add('comparison_files_'+pair,exists,'Transition raster, matrix and summary required')
  if not exists:continue
  summary=json.loads((root/'change_summary.json').read_text());add('pair_coverage_'+pair,summary.get('pair_coverage_gate_pass') is True,'At least 90% pairwise common valid coverage required')
  report_path=HERE/f'validation/bengaluru_{pair}.json'
  if not report_path.exists():add('gain_quality_'+pair,False,'Independent gain assessment missing');continue
  report=json.loads(report_path.read_text());errors=quality(report,'gain')+check_evidence(report,{p.name:p for p in required})
  if report.get('city')!='bengaluru' or report.get('epochs')!=[before,after]:errors.append('Validation scope does not match comparison')
  add('gain_quality_'+pair,not errors,'; '.join(errors) if errors else 'Gain thresholds, intervals and evidence pass metadata checks')
  for p in required+[report_path]:release_files[p.relative_to(ROOT).as_posix()]=p
 for name in ['access_control','review_permissions','restore_drill','performance_20_sessions','planning_uat','source_rights_review','publisher_authorization']:
  # Human operational acceptance is external evidence, not a UI checkbox.
  path=HERE/'operational_acceptance'/f'{name}.json';ok=False
  if path.exists():
   item=json.loads(path.read_text());ok=item.get('decision')=='accepted' and bool(item.get('reviewer_id')) and bool(item.get('evidence_path'))
   if ok:
    try:
     evidence=(ROOT/item['evidence_path']).resolve();evidence.relative_to(ROOT.resolve());ok=evidence.is_file() and item.get('evidence_sha256')==digest(evidence)
    except (ValueError,KeyError,TypeError):ok=False
  if ok and name=='performance_20_sessions':
   measures=item.get('measurements',{});ok=all(finite(measures.get(k)) for k in ['startup_p95_seconds','metrics_p95_seconds','concurrent_sessions','network_mbps'])
   if ok:ok=0<=measures['startup_p95_seconds']<=5 and 0<=measures['metrics_p95_seconds']<=2 and measures['concurrent_sessions']>=20 and math.isclose(measures['network_mbps'],20,abs_tol=.1)
  add('operational_'+name,ok,'Accepted operational review with checksum-bound evidence required')
  if ok:release_files[path.relative_to(ROOT).as_posix()]=path
 return {'scope':'Bengaluru pilot only','status':'ready_for_authorized_packaging' if all(c['pass'] for c in checks) else 'release_blocked','checks':checks,'passed':sum(c['pass'] for c in checks),'total':len(checks),'note':'Offline evidence validation cannot verify reviewer identity or replace server-side publisher authorization.'},release_files

def main():
 p=argparse.ArgumentParser();p.add_argument('--package',action='store_true');p.add_argument('--release-id');a=p.parse_args();report,files=readiness();(HERE/'readiness_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
 if not a.package:return
 if report['status']!='ready_for_authorized_packaging':raise SystemExit('Release gates failed; no release package created.')
 if not a.release_id or not all(c.isalnum() or c in '-_' for c in a.release_id):raise SystemExit('Use a release ID containing letters, digits, hyphens and underscores.')
 folder=HERE/'releases';folder.mkdir(exist_ok=True);dest=folder/(a.release_id+'.zip')
 if dest.exists():raise SystemExit('Release ID already exists; immutable package will not be overwritten.')
 # Explicit allowlist: never package source caches, credentials or arbitrary files.
 for p in [ROOT/'phase_01/class_taxonomy.json',ROOT/'phase_01/bengaluru_study_aoi_v1.geojson',ROOT/'phase_04/classify.py',ROOT/'phase_05/change_analysis.py',ROOT/'phase_03/preprocess.py']:files[p.relative_to(ROOT).as_posix()]=p
 manifest={'release_id':a.release_id,'scope':'Bengaluru','files':{name:{'sha256':digest(path),'bytes':path.stat().st_size} for name,path in files.items()},'readiness':report}
 temp=dest.with_suffix('.partial.zip')
 with zipfile.ZipFile(temp,'x',zipfile.ZIP_DEFLATED) as archive:
  for name,path in files.items():
   path.resolve().relative_to(ROOT.resolve())
   if digest(path)!=manifest['files'][name]['sha256']:raise RuntimeError('Artifact changed while packaging')
   archive.write(path,name)
  archive.writestr('release_manifest.json',json.dumps(manifest,indent=2)+'\n')
 with zipfile.ZipFile(temp) as archive:
  for name,item in manifest['files'].items():
   if hashlib.sha256(archive.read(name)).hexdigest()!=item['sha256']:raise RuntimeError('Archive integrity failure')
 temp.replace(dest);print('Verified package:',dest)
if __name__=='__main__':main()
