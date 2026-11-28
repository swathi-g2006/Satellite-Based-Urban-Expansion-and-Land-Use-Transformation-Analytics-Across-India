"""Train local proxy models, predict five epochs and calculate actual map transitions."""
from common import *
import argparse,csv,subprocess
import joblib,sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix,classification_report
from datetime import date

def features(sr,ix,window=None):
 a=sr.read(window=window,masked=True);b=ix.read(window=window,masked=True);x=np.concatenate([a.data,b.data]).astype('float32');ok=~np.ma.getmaskarray(a).any(axis=0)&~np.ma.getmaskarray(b).any(axis=0)&np.isfinite(x).all(axis=0);return x,ok
def train(city):
 c=config(city);base=ROOT/f'demo/expansion/{city}';models=base/'models';models.mkdir(exist_ok=True);mp=models/'baseline_2020_random_forest.joblib';rp=models/'training_and_proxy_evaluation.json';proxy=base/'proxy_labels/agreement_proxy_labels.tif';im=base/'imagery/2020';identity={n:digest(p) for n,p in [('proxy',proxy),('reflectance',im/'surface_reflectance.tif'),('indices',im/'spectral_indices.tif'),('method',Path(__file__))]}
 if mp.exists() and rp.exists() and read(rp).get('input_identity')==identity and read(rp)['model_sha256']==digest(mp):return joblib.load(mp),read(rp)
 with rasterio.open(proxy) as labels,rasterio.open(im/'surface_reflectance.tif') as s,rasterio.open(im/'spectral_indices.tif') as i:
  if labels.shape!=s.shape or labels.transform!=s.transform or labels.crs!=s.crs:raise ValueError('Training grids differ')
  truth=labels.read(1);x,ok=features(s,i);ok&=truth>0;h,w=truth.shape;rr,cc=np.indices(truth.shape);br=rr//32;bc=cc//32;fold=lambda r,c:((r*73856093)^(c*19349663))%5;hold=fold(br,bc)==0;tr=~hold
  for dr in [-1,0,1]:
   for dc in [-1,0,1]:tr&=fold(br+dr,bc+dc)!=0
  rng=np.random.default_rng(42);trainids=[];testids=[];weights=[];sampling={}
  for code in range(1,7):
   ti=np.flatnonzero(ok&tr&(truth==code));vi=np.flatnonzero(ok&hold&(truth==code))
   if len(ti)<30 or len(vi)<20:raise ValueError(f'{city}: insufficient proxy class {code}, train={len(ti)}, holdout={len(vi)}')
   a=rng.choice(ti,min(2000,len(ti)),replace=False);b=rng.choice(vi,min(1500,len(vi)),replace=False);trainids.extend(a);testids.extend(b);weights.extend([len(vi)/len(b)]*len(b));sampling[str(code)]={'training_population_pixels':len(ti),'holdout_population_pixels':len(vi),'training_samples':len(a),'holdout_samples':len(b)}
  flat=x.reshape(9,-1).T;y=truth.ravel();xt=flat[trainids];model=RandomForestClassifier(n_estimators=100,max_depth=18,min_samples_leaf=3,max_features='sqrt',class_weight='balanced_subsample',random_state=42,n_jobs=2);print('TRAINING',city,len(trainids),len(testids),flush=True);model.fit(xt,y[trainids]);joblib.dump(model,mp);pred=model.predict(flat[testids]);actual=y[testids];matrix=confusion_matrix(actual,pred,labels=range(1,7));weighted=confusion_matrix(actual,pred,labels=range(1,7),sample_weight=weights)
  record={'city':city,'status':'provisional_demo_model_trained','training_epoch':2020,'training_sample_count':len(trainids),'heldout_sample_count':len(testids),'input_identity':identity,'model_sha256':digest(mp),'model_parameters':model.get_params(),'training_label_source':read(base/'proxy_labels/metadata.json'),'sampling':sampling,'spatial_split':'32-pixel blocks; holdout fold 0; training excludes holdout and eight neighboring blocks','sample_proxy_agreement':float((pred==actual).mean()),'stratum_weighted_holdout_proxy_agreement':float(np.trace(weighted)/weighted.sum()),'confusion_matrix_against_proxy_map':matrix.tolist(),'weighted_confusion_matrix_against_proxy_map':weighted.tolist(),'per_class_proxy_agreement':classification_report(actual,pred,labels=list(range(1,7)),output_dict=True,zero_division=0),'feature_min':xt.min(axis=0).tolist(),'feature_max':xt.max(axis=0).tolist(),'runtime':{'numpy':np.__version__,'sklearn':sklearn.__version__,'rasterio':rasterio.__version__},'independent_ground_truth_accuracy':None,'provisional':True,'limitations':['Machine-generated training/evaluation labels are not independent ground truth','WorldCover agreement does not prove correct labels or stable cover','Proxy scores apply only to held-out 2020 pixels with valid features and agreeing map labels; unobserved areas and other years are not evaluated','2020 model transferred to other years; temporal-transfer accuracy unmeasured','Landsat 5 spectral differences, atmosphere and seasonal sampling can create false historical change','Hazy L5/7 observations (opacity 300-500) and L8/9 moderate aerosol are retained and flagged; atmospheric quality is not independently accepted','Vote scores are not calibrated probabilities','Mapped changes and areas are not accuracy-adjusted and have no independent uncertainty estimates','Study envelope is not a municipal boundary']};save(rp,record)
  with (models/'proxy_sample_locations.csv').open('w',newline='') as f:
   writer=csv.writer(f);writer.writerow(['grid_row','grid_col','proxy_class','split'])
   for split,ids in [('training',trainids),('heldout_proxy_evaluation',testids)]:
    for k in ids:writer.writerow([int(k)//w,int(k)%w,int(y[k]),split])
 return model,record

def predict(city,model,record,years=None):
 c=config(city);base=ROOT/f'demo/expansion/{city}';lo=np.array(record['feature_min']);hi=np.array(record['feature_max'])
 for year in (YEARS if years is None else years):
  source=base/f'imagery/{year}';prov=read(source/'provenance.json')
  if prov['coverage_pct']<=0:raise ValueError('No valid imagery')
  out=base/f'classifications/{year}';out.mkdir(parents=True,exist_ok=True);rp=out/'prediction_record.json';names=['land_cover.tif','maximum_class_probability.tif','quality_flags.tif'];hashes={n:digest(source/n) for n in ['surface_reflectance.tif','spectral_indices.tif','haze_affected.tif']}
  if rp.exists() and read(rp).get('model_sha256')==record['model_sha256'] and read(rp).get('feature_sha256')==hashes and all((out/n).exists() and digest(out/n)==read(rp)['output_sha256'][n] for n in names):print('PREDICTIONS REUSED',city,year,flush=True);continue
  total=low=ood=haze_count=0;counts=np.zeros(6,'int64');writers=[rasterio.open((out/n).with_suffix('.partial.tif'),'w',**profile(c,1,dtype,nodata)) for n,dtype,nodata in zip(names,['uint8','float32','uint8'],[0,-9999,255])]
  try:
   with rasterio.open(source/'surface_reflectance.tif') as sr,rasterio.open(source/'spectral_indices.tif') as ix,rasterio.open(source/'haze_affected.tif') as haze:
    for _,w in sr.block_windows(1):
     f,ok=features(sr,ix,w);xx=f[:,ok].T;cl=np.zeros(ok.shape,'uint8');pr=np.full(ok.shape,-9999,'float32');flag=np.full(ok.shape,255,'uint8')
     if len(xx):
      probs=model.predict_proba(xx);pred=model.classes_[probs.argmax(axis=1)];maxp=probs.max(axis=1).astype('float32');outside=((xx<lo)|(xx>hi)).any(axis=1);uncertain=maxp<.55;cl[ok]=pred;pr[ok]=maxp;hazy=haze.read(1,window=w)[ok]==1;flag[ok]=1+2*uncertain.astype('uint8')+4*outside.astype('uint8')+8*hazy.astype('uint8');haze_count+=int(hazy.sum());total+=len(xx);low+=int(uncertain.sum());ood+=int(outside.sum());counts+=np.bincount(pred,minlength=7)[1:7]
     for d,a in zip(writers,[cl,pr,flag]):d.write(a,1,window=w)
  finally:
   for d in writers:d.close()
  for n in names:
   p=out/n;p.with_suffix('.partial.tif').replace(p)
   with rasterio.open(p,'r+') as s:s.update_tags(result_status='PROVISIONAL_DEMONSTRATION',independent_validation='false',city=city,training_epoch='2020',model_sha256=record['model_sha256'])
  result={'city':city,'year':year,'status':'provisional_demo_predictions_complete','model_sha256':record['model_sha256'],'training_epoch':2020,'feature_sha256':hashes,'source_provenance':prov,'valid_pixels':total,'classification_coverage_pct':100*total/int(inside(c).sum()),'predicted_class_pixel_counts':counts.tolist(),'low_vote_score_fraction':low/max(total,1),'outside_training_feature_range_fraction':ood/max(total,1),'haze_affected_valid_pixel_fraction':haze_count/max(total,1),'quality_flags':{'1':'uncalibrated vote score','2':'maximum score below .55','4':'outside sampled training feature envelope','8':'at least one retained hazy or moderate-aerosol observation','255':'nodata'},'output_sha256':{n:digest(out/n) for n in names},'provisional':True,'independent_validation':False,'limitations':record['limitations']};save(rp,result);print('PREDICTIONS COMPLETE',city,year,round(result['classification_coverage_pct'],3),flush=True)

def representative(prov):
 dates=sorted(date.fromisoformat(d).toordinal() for d in prov['observation_dates']);n=len(dates);return date.fromordinal(dates[n//2] if n%2 else (dates[n//2-1]+dates[n//2])//2).isoformat()
def changes(city):
 c=config(city);base=ROOT/f'demo/expansion/{city}';results=[]
 for a,b in PAIRS:
  roots=[base/f'classifications/{y}' for y in (a,b)];records=[read(p/'prediction_record.json') for p in roots];pair=f'{a}_{b}';out=base/f'changes/{pair}';ap=base/f'approvals/{pair}.json';approval={'approved_for_provisional_demo':True,'provisional':True,'approved_for_change_analysis':False,'authorization_basis':'User requested four-city provisional demonstration expansion','before_epoch_date':representative(records[0]['source_provenance']),'after_epoch_date':representative(records[1]['source_provenance']),'epoch_date_method':'Median acquisition calendar date; even-count midpoint rounded down','before_sha256':digest(roots[0]/'land_cover.tif'),'after_sha256':digest(roots[1]/'land_cover.tif'),'aoi_sha256':digest(ROOT/c['aoi_file']),'taxonomy_sha256':digest(ROOT/'phase_01/class_taxonomy.json'),'seasonal_compatibility_reviewed':False,'sensor_consistency_reviewed':False,'independent_validation':False,'model_sha256':records[0]['model_sha256']}
  if not (out/'change_summary.json').exists() or read(out/'change_summary.json').get('approval')!=approval:
   save(ap,approval);print('CHANGE ANALYSIS',city,pair,flush=True);subprocess.run([sys.executable,str(ROOT/'phase_05/change_analysis.py'),'--provisional-demo','--before',str(roots[0]/'land_cover.tif'),'--after',str(roots[1]/'land_cover.tif'),'--aoi',str(ROOT/c['aoi_file']),'--approval',str(ap),'--output',str(out)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
  s=read(out/'change_summary.json');results.append({'pair':pair,'summary':s,'transition_sha256':digest(out/'transitions.tif')});print('CHANGE COMPLETE',city,pair,round(s['pair_coverage_pct'],3),flush=True)
 save(base/'change_results.json',{'city':city,'status':'provisional_demonstration_only','comparisons':results,'independent_ground_truth_accuracy':None})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--city',required=True);a=p.parse_args();model,record=train(a.city);predict(a.city,model,record);changes(a.city)
