"""Train an epoch classifier from reviewed labels and an explicitly approved input."""
import sys,json,csv,argparse,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np,rasterio

def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as stream:
  for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def main():
 p=argparse.ArgumentParser();p.add_argument('--year',type=int,required=True);p.add_argument('--composite-dir',type=Path,required=True);p.add_argument('--labels',type=Path,required=True);p.add_argument('--approval',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 approval=json.loads(a.approval.read_text());sr=a.composite_dir/'surface_reflectance.tif';ix=a.composite_dir/'spectral_indices.tif';prov=a.composite_dir/'provenance.json'
 if approval.get('approved_for_classification') is not True or approval.get('year')!=a.year:raise ValueError('Input is not approved for this epoch')
 if approval.get('provenance_sha256')!=hashlib.sha256(prov.read_bytes()).hexdigest():raise ValueError('Approval does not match input provenance')
 for source in [sr,ix]:
  if approval.get('raster_sha256',{}).get(source.name)!=digest(source):raise ValueError('Approval does not match feature raster content')
 if not json.loads(prov.read_text()).get('coverage_gate_pass'):raise ValueError('Composite fails coverage gate')
 rows=list(csv.DictReader(a.labels.open(newline='')));rows=[r for r in rows if r.get('epoch')==str(a.year) and r.get('aoi_id')=='bengaluru']
 if not rows:raise ValueError('No Bengaluru reference labels for this epoch')
 x=[];y=[];splits=[];ids=set();pixels=set();blocks={};audit=[]
 with rasterio.open(sr) as s,rasterio.open(ix) as i:
  if s.crs!=i.crs or s.transform!=i.transform or s.shape!=i.shape or s.count!=6 or i.count!=3:raise ValueError('Feature rasters do not share the required grid and bands')
  for r in rows:
   sid=r['sample_id'];rr=int(r['grid_row']);cc=int(r['grid_col']);split=r['dataset_split'];code=int(r['reference_class_code'])
   if sid in ids or (rr,cc) in pixels:raise ValueError('Duplicate sample ID or reference pixel')
   ids.add(sid);pixels.add((rr,cc))
   if not 0<=rr<s.height or not 0<=cc<s.width:raise ValueError('Reference pixel outside grid')
   if split not in ['training','tuning','evaluation'] or code not in range(1,7):raise ValueError('Invalid split or class code')
   if r.get('adjudication_status')!='accepted' or not all(r.get(k) for k in ['evidence_source','evidence_acquisition_date','rights_reference','interpreter_id','reference_version']):raise ValueError('Label requires accepted adjudication and dated evidence')
   if not str(r['evidence_acquisition_date']).startswith(str(a.year)):raise ValueError('Reference evidence is not from target year')
   block=(rr//32,cc//32)
   # One-block buffer protects neighboring train/tuning/evaluation areas.
   for (br,bc),used in blocks.items():
    if abs(br-block[0])<=1 and abs(bc-block[1])<=1 and used!=split:raise ValueError('Spatial splits overlap or violate one-block buffer')
   blocks[block]=split
   window=rasterio.windows.Window(cc,rr,1,1);f=np.ma.concatenate([s.read(window=window,masked=True).reshape(6),i.read(window=window,masked=True).reshape(3)])
   if np.ma.is_masked(f) or not np.isfinite(f).all():raise ValueError('Label falls on invalid feature pixel')
   x.append(f);y.append(code);splits.append(split);audit.append({'sample_id':sid,'split':split,'class':code,'row':rr,'col':cc})
  profile=s.profile.copy()
 x=np.asarray(x);y=np.asarray(y);splits=np.asarray(splits);train=splits=='training'
 if set(y[train])!=set(range(1,7)):raise ValueError('Training must contain all six classes')
 if min(int((y[train]==k).sum()) for k in range(1,7))<50:raise ValueError('At least 50 reviewed training pixels per class required')
 from sklearn.ensemble import RandomForestClassifier
 import joblib,sklearn,scipy
 model=RandomForestClassifier(n_estimators=300,class_weight='balanced_subsample',random_state=42,n_jobs=-1);model.fit(x[train],y[train])
 a.output.mkdir(parents=True,exist_ok=True);joblib.dump(model,a.output/'model.joblib')
 # Evaluation labels are held out for a separate probability-sample accuracy study.
 (a.output/'training_record.json').write_text(json.dumps({'year':a.year,'training_samples':int(train.sum()),'model_sha256':digest(a.output/'model.joblib'),'runtime_versions':{'numpy':np.__version__,'rasterio':rasterio.__version__,'scikit_learn':sklearn.__version__,'scipy':scipy.__version__,'joblib':joblib.__version__},'feature_order':['blue','green','red','nir08','swir16','swir22','NDVI','NDBI','MNDWI'],'class_codes':model.classes_.tolist(),'labels_sha256':hashlib.sha256(a.labels.read_bytes()).hexdigest(),'approval':approval,'sample_audit':audit,'status':'prediction_in_progress','independent_accuracy':'Not computed; evaluation labels require design-weighted assessment'},indent=2)+'\n')
 with rasterio.open(sr) as s,rasterio.open(ix) as i:
  profile.update(count=1,dtype='uint8',nodata=0)
  pp=profile.copy();pp.update(dtype='float32',nodata=-9999)
  qp=profile.copy();qp.update(nodata=255)
  with rasterio.open(a.output/'land_cover.tif','w',**profile) as dst,rasterio.open(a.output/'maximum_class_probability.tif','w',**pp) as prob,rasterio.open(a.output/'quality_flags.tif','w',**qp) as quality:
   for _,w in s.block_windows(1):
    f=np.ma.concatenate([s.read(window=w,masked=True),i.read(window=w,masked=True)]);valid=~np.ma.getmaskarray(f).any(axis=0)&np.isfinite(f.data).all(axis=0)
    classes=np.zeros(valid.shape,'uint8');confidence=np.full(valid.shape,-9999,'float32');flags=np.full(valid.shape,255,'uint8')
    if valid.any():
     probabilities=model.predict_proba(f.data[:,valid].T);classes[valid]=model.classes_[probabilities.argmax(axis=1)];confidence[valid]=probabilities.max(axis=1);flags[valid]=1
    dst.write(classes,1,window=w);prob.write(confidence,1,window=w);quality.write(flags,1,window=w)
 # Flag 1 means probability not calibrated, not a correctness estimate.
 record_path=a.output/'training_record.json';record=json.loads(record_path.read_text());record['status']='candidate_predictions_complete_accuracy_pending';record['output_sha256']={name:digest(a.output/name) for name in ['land_cover.tif','maximum_class_probability.tif','quality_flags.tif']};record_path.write_text(json.dumps(record,indent=2)+'\n')
 print('Candidate classification generated; independent accuracy and probability calibration remain required.')
if __name__=='__main__':main()
