"""Provisional map-trained demonstration: no independent accuracy claims."""
import sys,json,hashlib,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np,rasterio,joblib,sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix,classification_report
OUT=ROOT/'demo';MODELS=OUT/'models';MODELS.mkdir(exist_ok=True)
YEARS=[2010,2015,2020,2025,2026]
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def source(y):return ROOT/'phase_03'/('outputs_sen2cor' if y>=2025 else 'outputs')/str(y)
def calibration(y):
 p=ROOT/f'phase_03/local_sensor_calibration_{y}.json'
 if y<2025:return None
 r=json.loads(p.read_text())
 if not r['all_proposed_tolerances_pass']:raise ValueError('Relative calibration technical tolerances failed')
 return r

def features(s,i,y,window=None):
 sr=s.read(window=window,masked=True);ix=i.read(window=window,masked=True);valid=~np.ma.getmaskarray(sr).any(axis=0)&~np.ma.getmaskarray(ix).any(axis=0)&np.isfinite(sr.data).all(axis=0)&np.isfinite(ix.data).all(axis=0)
 if y>=2025:
  r=CAL[y];a=sr.data.astype('float32').copy()
  for b,co in enumerate(r['bands']):a[b]=a[b]*co['slope']+co['intercept']
  new=[]
  for aa,bb in [(a[3],a[2]),(a[4],a[3]),(a[1],a[4])]:
   den=aa+bb;valid&=np.abs(den)>1e-6;v=np.zeros(den.shape,'float32');np.divide(aa-bb,den,out=v,where=np.abs(den)>1e-6);new.append(v)
  f=np.concatenate([a,np.stack(new)])
 else:f=np.concatenate([sr.data,ix.data]).astype('float32')
 valid&=np.isfinite(f).all(axis=0);return f,valid
CAL={y:calibration(y) for y in [2025,2026]}
proxy=OUT/'proxy_labels/agreement_proxy_labels.tif';metadata=json.loads((OUT/'proxy_labels/metadata.json').read_text());modelpath=MODELS/'baseline_2020_random_forest.joblib';recordpath=MODELS/'training_and_proxy_evaluation.json'
identity={'proxy_sha256':digest(proxy),'training_surface_reflectance_sha256':digest(source(2020)/'surface_reflectance.tif'),'training_indices_sha256':digest(source(2020)/'spectral_indices.tif'),'method_sha256':digest(Path(__file__))}
record=json.loads(recordpath.read_text()) if recordpath.exists() else {}
if not modelpath.exists() or record.get('input_identity')!=identity or record.get('model_sha256')!=digest(modelpath):
 with rasterio.open(proxy) as labels,rasterio.open(source(2020)/'surface_reflectance.tif') as s,rasterio.open(source(2020)/'spectral_indices.tif') as i:
  if labels.shape!=s.shape or labels.crs!=s.crs or labels.transform!=s.transform:raise ValueError('Proxy label and feature grids differ')
  truth=labels.read(1);f,good=features(s,i,2020);good&=truth>0;h,w=truth.shape;rr,cc=np.indices((h,w));br=rr//32;bc=cc//32;fold=lambda r,c:((r*73856093)^(c*19349663))%5;hold=fold(br,bc)==0;train=~hold
  for dr in [-1,0,1]:
   for dc in [-1,0,1]:train&=fold(br+dr,bc+dc)!=0
  rng=np.random.default_rng(42);train_ids=[];test_ids=[];weights=[];sampling={}
  for code in range(1,7):
   ti=np.flatnonzero(good&train&(truth==code));vi=np.flatnonzero(good&hold&(truth==code))
   if len(ti)<30 or len(vi)<20:raise ValueError(f'Class {code} has insufficient proxy samples: training {len(ti)}, evaluation {len(vi)}')
   a=rng.choice(ti,min(2000,len(ti)),replace=False);b=rng.choice(vi,min(1500,len(vi)),replace=False);train_ids.extend(a);test_ids.extend(b);weights.extend([len(vi)/len(b)]*len(b));sampling[str(code)]={'training_population_pixels':len(ti),'holdout_population_pixels':len(vi),'training_samples':len(a),'holdout_samples':len(b)}
  train_ids=np.asarray(train_ids);test_ids=np.asarray(test_ids);flat=f.reshape(9,-1).T;y=truth.ravel();xtrain=flat[train_ids];ytrain=y[train_ids]
  print('TRAINING',len(train_ids),'proxy samples; spatial holdout',len(test_ids),flush=True)
  model=RandomForestClassifier(n_estimators=100,max_depth=18,min_samples_leaf=3,max_features='sqrt',class_weight='balanced_subsample',random_state=42,n_jobs=2);model.fit(xtrain,ytrain);joblib.dump(model,modelpath)
  probs=np.round(model.predict_proba(flat[test_ids]),8);pred=model.classes_[probs.argmax(axis=1)];actual=y[test_ids];matrix=confusion_matrix(actual,pred,labels=list(range(1,7)));weighted=confusion_matrix(actual,pred,labels=list(range(1,7)),sample_weight=weights)
  record={'status':'provisional_demo_model_trained','input_identity':identity,'model_sha256':digest(modelpath),'training_epoch':2020,'training_label_source':metadata,'sampling':sampling,'spatial_split':'32-pixel blocks; holdout fold 0; training excludes holdout blocks and their eight neighbors','model_parameters':model.get_params(),'training_sample_count':len(train_ids),'heldout_sample_count':len(test_ids),'sample_proxy_agreement':float((pred==actual).mean()),'stratum_weighted_holdout_proxy_agreement':float(np.trace(weighted)/weighted.sum()),'confusion_matrix_against_proxy_map':matrix.tolist(),'weighted_confusion_matrix_against_proxy_map':weighted.tolist(),'per_class_proxy_agreement':classification_report(actual,pred,labels=list(range(1,7)),output_dict=True,zero_division=0),'feature_min':xtrain.min(axis=0).tolist(),'feature_max':xtrain.max(axis=0).tolist(),'runtime':{'numpy':np.__version__,'sklearn':sklearn.__version__,'rasterio':rasterio.__version__},'independent_ground_truth_accuracy':None,'provisional':True,'limitations':['Training and evaluation labels are generated maps, not independent ground truth','2020/2021 mapped-label agreement does not prove unchanged cover or correct labels','2020 model is transferred to other epochs; their temporal-transfer accuracy is unmeasured','Older Landsat spectral differences and seasonal sampling differences may create apparent change','Sentinel-2 uses local empirical relative calibration, not independently validated physical harmonization','Probabilities are uncalibrated vote scores; no planning/publication acceptance claimed']}
  recordpath.write_text(json.dumps(record,indent=2)+'\n')
  with (MODELS/'proxy_sample_locations.csv').open('w',newline='') as file:
   writer=csv.writer(file);writer.writerow(['grid_row','grid_col','proxy_class','split','label_type'])
   for split,ids in [('training',train_ids),('heldout_proxy_evaluation',test_ids)]:
    for idx in ids:writer.writerow([int(idx)//w,int(idx)%w,int(y[int(idx)]),split,'machine_generated_map'])
  del f,flat,xtrain,truth,rr,cc,br,bc,good,train,hold
else:model=joblib.load(modelpath)
print('HELDOUT PROXY MAP AGREEMENT',record['sample_proxy_agreement'],'not independent accuracy',flush=True)
for year in YEARS:
 base=source(year);out=ROOT/f'phase_04/demo_outputs/{year}';out.mkdir(parents=True,exist_ok=True);rp=out/'prediction_record.json';inputs={n:digest(base/n) for n in ['surface_reflectance.tif','spectral_indices.tif']};calhash=digest(ROOT/f'phase_03/local_sensor_calibration_{year}.json') if year>=2025 else None;previous=json.loads(rp.read_text()) if rp.exists() else {};names=['land_cover.tif','maximum_class_probability.tif','quality_flags.tif']
 if previous.get('status')=='provisional_demo_predictions_complete' and previous.get('model_sha256')==record['model_sha256'] and previous.get('feature_sha256')==inputs and previous.get('calibration_sha256')==calhash and all((out/n).exists() and previous.get('output_sha256',{}).get(n)==digest(out/n) for n in names):print('PREDICTIONS REUSED',year,flush=True);continue
 prediction={'year':year,'status':'prediction_in_progress','training_epoch':2020,'model_sha256':record['model_sha256'],'feature_sha256':inputs,'calibration_sha256':calhash,'provisional':True,'independent_validation':False};rp.write_text(json.dumps(prediction,indent=2)+'\n')
 with rasterio.open(base/'surface_reflectance.tif') as s,rasterio.open(base/'spectral_indices.tif') as i:
  profile=s.profile.copy();profile.update(count=1,dtype='uint8',nodata=0);pp=profile.copy();pp.update(dtype='float32',nodata=-9999);qp=profile.copy();qp.update(nodata=255);total=uncertain=ood=0;class_counts=np.zeros(6,'int64')
  with rasterio.open(out/'land_cover.partial.tif','w',**profile) as dst,rasterio.open(out/'maximum_class_probability.partial.tif','w',**pp) as prob,rasterio.open(out/'quality_flags.partial.tif','w',**qp) as flags:
   for block,(_,window) in enumerate(s.block_windows(1)):
    f,valid=features(s,i,year,window);classes=np.zeros(valid.shape,'uint8');confidence=np.full(valid.shape,-9999,'float32');quality=np.full(valid.shape,255,'uint8')
    if valid.any():
     x=f[:,valid].T;p=np.round(model.predict_proba(x),8);mapped=model.classes_[p.argmax(axis=1)];maximum=p.max(axis=1);outside=((x<np.asarray(record['feature_min']))|(x>np.asarray(record['feature_max']))).any(axis=1);classes[valid]=mapped;confidence[valid]=maximum;quality[valid]=1+2*(maximum<.55).astype('uint8')+4*outside.astype('uint8');total+=int(valid.sum());uncertain+=int((maximum<.55).sum());ood+=int(outside.sum());class_counts+=np.bincount(mapped,minlength=7)[1:7]
    dst.write(classes,1,window=window);prob.write(confidence,1,window=window);flags.write(quality,1,window=window)
    if block%25==0:print('PREDICTING',year,'block',block,flush=True)
 for name in names:
  temp=out/(Path(name).stem+'.partial.tif')
  with rasterio.open(temp) as src:
   for _,window in src.block_windows(1):src.read(window=window)
  temp.replace(out/name)
 with rasterio.open(base/'valid_observation_count.tif') as src:inside=src.read(1)!=65535
 prediction.update(status='provisional_demo_predictions_complete',source_provenance=json.loads((base/'provenance.json').read_text()),valid_pixels=total,classification_coverage_pct=100*total/int(inside.sum()),predicted_class_pixel_counts=class_counts.tolist(),low_vote_score_fraction=uncertain/max(total,1),outside_training_feature_range_fraction=ood/max(total,1),quality_flags={'1':'uncalibrated vote scores','2':'maximum vote score below 0.55','4':'outside sampled training feature envelope','255':'nodata'},output_sha256={n:digest(out/n) for n in names},limitations=record['limitations']);rp.write_text(json.dumps(prediction,indent=2)+'\n');print('PREDICTIONS COMPLETE',year,'coverage',prediction['classification_coverage_pct'],flush=True)
print('PROVISIONAL_DEMO_CLASSIFICATIONS_FINISHED',flush=True)
