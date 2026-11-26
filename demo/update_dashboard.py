"""Add clearly provisional predictions/results without changing the inspector tools."""
import sys,json,subprocess,shutil,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import rasterio,numpy as np
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--as-of',required=True);args=p.parse_args()
subprocess.run([sys.executable,str(ROOT/'phase_06/build_dashboard.py'),'--as-of',args.as_of],check=True,cwd=ROOT)
out=ROOT/'phase_06/dist';path=out/'data.js';D=json.loads(path.read_text(encoding='utf-8').removeprefix('window.PROJECT_DATA = ').strip().removesuffix(';'));downloads=out/'downloads';downloads.mkdir(exist_ok=True)
palette=np.array([[62,72,82],[203,120,93],[203,169,64],[67,134,106],[135,173,99],[86,143,174],[182,164,139]],'uint8');maps={};inside=None
for e in D['epochs']:
 y=e['year'];base=ROOT/f'phase_04/demo_outputs/{y}';record=json.loads((base/'prediction_record.json').read_text())
 if record['status']!='provisional_demo_predictions_complete':raise ValueError('Prediction incomplete')
 with rasterio.open(base/'land_cover.tif') as src:
  if inside is None:
   with rasterio.open(ROOT/f'phase_03/outputs/{y}/valid_observation_count.tif') as count:inside=count.read(1)!=65535
  full=src.read(1);maps[y]=full;small=src.read(1,out_shape=(900,round(900*src.width/src.height)))
 Image.fromarray(palette[small]).save(out/f'previews/classes_{y}.png',optimize=True);shutil.copyfile(base/'land_cover.tif',downloads/f'provisional_land_cover_{y}.tif')
 with rasterio.open(downloads/f'provisional_land_cover_{y}.tif','r+') as dest:
  dest.update_tags(result_status='PROVISIONAL_DEMONSTRATION',independent_validation='false',training_epoch='2020',model_sha256=record['model_sha256'],label_source='Machine-generated ESA WorldCover maps',class_codes=json.dumps({1:'built_up',2:'cropland',3:'woody_vegetation',4:'other_vegetation',5:'water',6:'bare_ground'}));dest.set_band_description(1,'provisional_predicted_class_code');dest.write_colormap(1,{j:tuple(map(int,palette[j]))+(0 if j==0 else 255,) for j in range(7)})
 e.update(classificationPreview=f'previews/classes_{y}.png',classificationDownload=f'downloads/provisional_land_cover_{y}.tif',classificationCoverage=record['classification_coverage_pct'],lowVoteFraction=record['low_vote_score_fraction'],outsideTrainingRangeFraction=record['outside_training_feature_range_fraction'],provisional=True)
D['classificationPairs']={}
for a in maps:
 for b in maps:
  if a<b:D['classificationPairs'][f'{a}_{b}']={'commonValidPixelsPct':float(100*((maps[a]>0)&(maps[b]>0)&inside).sum()/inside.sum()),'gridMatches':True}
for path in sorted((ROOT/'phase_05/demo_outputs').glob('*/change_summary.json')):
 summary=json.loads(path.read_text())
 if summary.get('provisional_demo') is True and summary.get('eligible_for_provisional_demo') is True and not any(r['pair']==path.parent.name for r in D['results']):D['results'].append({'pair':path.parent.name,'summary':summary,'provisional':True})
report=json.loads((ROOT/'demo/models/training_and_proxy_evaluation.json').read_text());D['demoModel']={k:report[k] for k in ['training_epoch','training_sample_count','heldout_sample_count','sample_proxy_agreement','stratum_weighted_holdout_proxy_agreement','per_class_proxy_agreement','model_sha256','limitations']};D['demoModel']['evaluationType']='Held-out agreement with machine-generated map labels; not independent accuracy';D['provisionalDemo']=True
for n in range(4,9):
 p=ROOT/f'phase_{n:02d}/progress.json'
 if p.exists():
  state=json.loads(p.read_text());D['phases']=[r for r in D['phases'] if r['phase']!=n]+[{'phase':n,'status':state.get('status')}]
text='window.PROJECT_DATA = '+json.dumps(D,ensure_ascii=False).replace('<','\\u003c')+';\n';tmp=out/'data.tmp.js';tmp.write_text(text,encoding='utf-8');tmp.replace(out/'data.js')
print(json.dumps({'classifiedEpochs':len(maps),'provisionalComparisons':sum(bool(r.get('provisional')) for r in D['results']),'independentlyValidated':False}))
