"""Diagnostic local cross-sensor calibration using near-date pairs and spatial holdout."""
import sys,json,argparse,hashlib
from pathlib import Path
from datetime import date
R=Path(__file__).resolve().parent;W=R.parent;sys.path.insert(0,str(W/'.runtime/geospatial'));sys.path.insert(0,str(R))
import numpy as np,rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from stage_imagery import target
from preprocess import BANDS,mask
from sklearn.linear_model import HuberRegressor
H=(target['height']+7)//8;C=(target['width']+7)//8

def sample(scene):
 def read(k):
  with rasterio.open(W/scene['files'][k]) as src:
   with WarpedVRT(src,**target,src_nodata=src.nodata,nodata=65535 if k in ['qa_pixel','qa_radsat'] else (0 if k in BANDS else -9999)) as v:return v.read(1,out_shape=(H,C),resampling=Resampling.nearest)
 q=read('qa_pixel');sat=read('qa_radsat');a=read('atmospheric');raw=np.stack([read(b) for b in BANDS]);valid=mask(q,sat,scene['platform'],a)&(q!=65535)&(sat!=65535)&(a!=-9999)&np.all((raw!=0)&(raw!=65535),axis=0)
 x=raw.astype('float32')*(.0001 if scene['platform']=='SENTINEL_2' else .0000275)-(.1 if scene['platform']=='SENTINEL_2' else .2);x[:,~valid]=np.nan;return x

def mosaic(scenes):
 out=np.full((6,H,C),np.nan,'float32')
 for scene in scenes:
  x=sample(scene);take=~np.isfinite(out[0])&np.isfinite(x[0]);out[:,take]=x[:,take]
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--year',type=int,required=True);a=p.parse_args();y=a.year
 s2p=R/f'manifest_sen2cor_{y}.json';lsp=R/f'manifest_{y}.json'
 s2=json.loads(s2p.read_text())['scenes'];ls=json.loads(lsp.read_text())['scenes'];dates=sorted({s['date'] for s in ls});xs=[];ys=[];positions=[];pairs=[]
 rr,cc=np.indices((H,C));br=((rr+.5)*target['height']/H).astype(int)//64;bc=((cc+.5)*target['width']/C).astype(int)//64
 fold=lambda r,c:((r*73856093)^(c*19349663))%5
 hold=fold(br,bc)==0;train=~hold
 for dr in [-1,0,1]:
  for dc in [-1,0,1]:train&=fold(br+dr,bc+dc)!=0
 for d in sorted({s['date'] for s in s2}):
  near=min(dates,key=lambda v:(abs((date.fromisoformat(v)-date.fromisoformat(d)).days),v));delta=abs((date.fromisoformat(near)-date.fromisoformat(d)).days)
  if delta>3:continue
  x=mosaic([s for s in s2 if s['date']==d]);z=mosaic([s for s in ls if s['date']==near]);good=np.isfinite(x).all(axis=0)&np.isfinite(z).all(axis=0)&np.all((x>=0)&(x<=1)&(z>=0)&(z<=1),axis=0)
  nd=lambda v:(v[3]-v[2])/(v[3]+v[2]+1e-6)
  good&=np.abs(nd(x)-nd(z))<=.1
  xs.append(x[:,good].T);ys.append(z[:,good].T);positions.append(np.stack([train[good],hold[good]],axis=1));pairs.append({'s2_date':d,'landsat_date':near,'offset_days':delta,'qualified_samples':int(good.sum())});print('PAIRED',d,near,int(good.sum()),flush=True)
 if not xs:raise ValueError('No suitable near-date image pairs')
 x=np.concatenate(xs);z=np.concatenate(ys);split=np.concatenate(positions);training=split[:,0];test=split[:,1]
 if training.sum()<1000 or test.sum()<1000:raise ValueError('Insufficient spatially separated calibration samples')
 results=[]
 for i,name in enumerate(BANDS):
  model=HuberRegressor(alpha=0,max_iter=500).fit(x[training,i,None],z[training,i]);pred=model.predict(x[test,i,None]);delta=pred-z[test,i];raw=x[test,i]-z[test,i]
  result={'band':name,'slope':float(model.coef_[0]),'intercept':float(model.intercept_),'holdout_median_bias':float(np.median(delta)),'holdout_median_absolute_error':float(np.median(np.abs(delta))),'uncorrected_median_absolute_error':float(np.median(np.abs(raw))),'holdout_p95_absolute_error':float(np.percentile(np.abs(delta),95))};result['proposed_technical_tolerance_pass']=bool(.5<=result['slope']<=1.5 and abs(result['intercept'])<=.1 and abs(result['holdout_median_bias'])<=.01 and result['holdout_median_absolute_error']<=.04 and result['holdout_median_absolute_error']<=result['uncorrected_median_absolute_error']);results.append(result);print(json.dumps(result),flush=True)
 report={'year':y,'method':'Per-band Huber regression from Sen2Cor to near-date Landsat; at most three calendar days offset; approximate 240 m systematic grid; NDVI agreement within 0.1; spatial 64-pixel blocks with one-block training buffer around holdout blocks','training_samples':int(training.sum()),'spatial_holdout_samples':int(test.sum()),'pairs':pairs,'bands':results,'all_proposed_tolerances_pass':all(b['proposed_technical_tolerance_pass'] for b in results),'source_manifest_sha256':{'s2':hashlib.sha256(s2p.read_bytes()).hexdigest(),'landsat':hashlib.sha256(lsp.read_bytes()).hexdigest()},'method_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limitations':['Relative agreement with Landsat is not independent surface-reflectance truth or classification accuracy','Stability filter and available clear pixels constrain the calibration population','Tolerances are proposed technical criteria, not approved scientific release gates','No human or independent scientific acceptance is recorded']}
 (R/f'local_sensor_calibration_{y}.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
