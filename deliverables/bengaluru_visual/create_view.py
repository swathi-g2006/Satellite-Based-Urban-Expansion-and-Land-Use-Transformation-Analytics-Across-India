"""Reproducible exploratory visual from downloaded Bengaluru reflectance."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np
import rasterio
from rasterio.enums import Resampling
from sklearn.preprocessing import StandardScaler
from sklearn.mixture import GaussianMixture
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

OUT=Path(__file__).resolve().parent
SOURCE=ROOT/'phase_03/outputs_sen2cor/2025/surface_reflectance.tif'
with rasterio.open(SOURCE) as src:
    h=1200;w=round(h*src.width/src.height)
    a=src.read(out_shape=(6,h,w),resampling=Resampling.nearest,masked=True)
    extent=[src.bounds.left/1000,src.bounds.right/1000,src.bounds.bottom/1000,src.bounds.top/1000]
valid=~np.ma.getmaskarray(a).any(axis=0)
a=a.filled(np.nan);blue,green,red,nir,s1,s2=a
def ratio(x,y):
    return np.divide(x-y,x+y,out=np.full(x.shape,np.nan),where=np.abs(x+y)>1e-6)
ndvi=ratio(nir,red);ndbi=ratio(s1,nir);mndwi=ratio(green,s1)
features=np.moveaxis(np.concatenate([a,np.stack([ndvi,ndbi,mndwi])]),0,-1)
valid &= np.isfinite(features).all(axis=-1)
x=features[valid];rng=np.random.default_rng(42)
sample=x[rng.choice(len(x),min(40000,len(x)),replace=False)]
scaler=StandardScaler().fit(sample)
model=GaussianMixture(n_components=5,covariance_type='diag',random_state=42,n_init=2,max_iter=150,reg_covar=1e-4).fit(scaler.transform(sample))
centers=scaler.inverse_transform(model.means_)
# Describe spectral signatures only; names are hypotheses, not reference labels.
remaining=set(range(5));water=max(remaining,key=lambda i:centers[i,8]);remaining.remove(water)
veg=sorted(remaining,key=lambda i:centers[i,6],reverse=True)[:2]
remaining-=set(veg)
order=[water,*veg,*sorted(remaining,key=lambda i:centers[i,:3].mean())]
names=['Water-like','High vegetation','Mixed vegetation','Dark built / soil mix','Bright built / soil mix']
colors=['#2786dc','#176838','#97cd56','#c16c70','#eac578']
prob=np.full((5,h,w),np.nan,dtype='float32')
p=np.empty((len(x),5),dtype='float32')
for start in range(0,len(x),100000):p[start:start+100000]=model.predict_proba(scaler.transform(x[start:start+100000]))[:,order]
prob[:,valid]=p.T
classes=np.full((h,w),np.nan);classes[valid]=p.argmax(axis=1)
rgb=np.clip((np.moveaxis(a[[2,1,0]],0,-1)-.015)/.27,0,1)**.85
rgb[~valid]=[.12,.15,.19]
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':'#e9eef5','axes.labelcolor':'#b9c5d5','xtick.color':'#b9c5d5','ytick.color':'#b9c5d5','axes.edgecolor':'#465265','font.size':10,'savefig.facecolor':'#0c131e'})
fig=plt.figure(figsize=(18,17),facecolor='#0c131e')
gs=fig.add_gridspec(2,2,left=.055,right=.96,bottom=.105,top=.86,hspace=.27,wspace=.17)
def setup(ax,title):
    ax.set_facecolor('#202a36');ax.set_title(title,loc='left',fontsize=16,fontweight='bold',pad=15)
    ax.set_xlabel('Easting (km)');ax.set_ylabel('Northing (km)');ax.tick_params(labelsize=8)
ax=fig.add_subplot(gs[0,0]);setup(ax,'01  Satellite imagery · natural colour');ax.imshow(rgb,extent=extent)
ax=fig.add_subplot(gs[0,1]);setup(ax,'02  Exploratory spectral classification')
ax.imshow(np.ma.masked_invalid(classes),extent=extent,cmap=ListedColormap(colors),vmin=-.5,vmax=4.5,interpolation='nearest')
ax.legend(handles=[Patch(color=c,label=n) for c,n in zip(colors,names)],loc='lower left',fontsize=8,facecolor='#131d2c',labelcolor='white',framealpha=.95)
ax=fig.add_subplot(gs[1,0]);setup(ax,'03  NDVI · vegetation intensity')
im=ax.imshow(np.ma.masked_where(~valid,ndvi),extent=extent,cmap='RdYlGn',vmin=-1,vmax=1)
fig.colorbar(im,ax=ax,fraction=.035,pad=.025,label='NDVI (NIR − red) / (NIR + red)')
sub=gs[1,1].subgridspec(2,3,wspace=.13,hspace=.25)
for i in range(5):
    ax=fig.add_subplot(sub[i//3,i%3]);ax.set_facecolor('#202a36')
    im=ax.imshow(np.ma.masked_invalid(prob[i]),extent=extent,cmap='viridis',vmin=0,vmax=1)
    ax.set_title(names[i],fontsize=9);ax.set_xticks([]);ax.set_yticks([])
    fig.colorbar(im,ax=ax,fraction=.04,pad=.02,ticks=[0,1])
ax=fig.add_subplot(sub[1,2]);ax.axis('off');ax.text(0,1,'04  Membership\nprobability maps',fontsize=14,fontweight='bold',va='top');ax.text(0,.62,'P(spectral cluster | pixel)\n\nUnsupervised model.\nNot calibrated land-cover\nconfidence or accuracy.',fontsize=10,va='top',linespacing=1.5)
fig.text(.055,.955,'BENGALURU  /  LANDSCAPE EXPLORER',fontsize=26,fontweight='bold')
fig.text(.055,.927,'2025 · Sentinel-2 Level-2A · selected January–March observations · common 30 m grid',fontsize=13,color='#b3c5d9')
fig.text(.055,.905,'Same extent in every panel · project study envelope, not municipal boundary · north up · UTM 43N',fontsize=11,color='#b3c5d9')
fig.text(.055,.035,'EXPLORATORY: spectral groups can mix land-cover types. No training labels or independent accuracy assessment are available.\nSource composite is pending validation; grey pixels are unavailable. Display sampled to 1,200 rows; no additional spatial detail is created.',fontsize=11,color='#e7c78b',linespacing=1.7)
fig.savefig(OUT/'Bengaluru_2025_four_panel.png',dpi=160)
plt.close(fig)
plt.imsave(OUT/'satellite_rgb.png',rgb)
assets=ROOT/'phase_06/dist/bengaluru';assets.mkdir(parents=True,exist_ok=True)
plt.imsave(assets/'satellite.png',rgb)
plt.imsave(assets/'classification.png',np.ma.masked_invalid(classes),cmap=ListedColormap(colors),vmin=-.5,vmax=4.5)
plt.imsave(assets/'ndvi.png',np.ma.masked_where(~valid,ndvi),cmap='RdYlGn',vmin=-1,vmax=1)
for i in range(5):plt.imsave(assets/f'probability-{i}.png',np.ma.masked_invalid(prob[i]),cmap='viridis',vmin=0,vmax=1)
(assets/'metadata.json').write_text(json.dumps({'city':'Bengaluru','year':2025,'width':w,'height':h,'extent_utm_km':extent,'classes':names,'colors':colors,'probability':'Uncalibrated spectral-cluster membership','native_project_grid_m':30},indent=2))
report={'source':str(SOURCE.relative_to(ROOT)),'year':2025,'grid_m':30,'visual_sample_shape':[h,w],'method':'5-component diagonal Gaussian mixture on six reflectance bands plus NDVI, NDBI and MNDWI; 40,000-pixel deterministic training sample; standardized features','class_names':names,'cluster_centers':centers[order].tolist(),'probability_meaning':'Uncalibrated posterior spectral-cluster membership; not validated land-cover probability','valid_display_pixels':int(valid.sum()),'converged':bool(model.converged_),'seed':42}
(OUT/'method.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'output':str(OUT/'Bengaluru_2025_four_panel.png'),'model_converged':bool(model.converged_),'valid_pixels':int(valid.sum())}))
