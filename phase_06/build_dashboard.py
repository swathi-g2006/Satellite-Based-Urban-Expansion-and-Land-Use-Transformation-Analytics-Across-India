"""Package local, read-only pipeline evidence for the planner dashboard."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np,rasterio
from PIL import Image

def main():
 p=argparse.ArgumentParser();p.add_argument('--as-of',required=True);a=p.parse_args()
 out=ROOT/'phase_06/dist';(out/'previews').mkdir(parents=True,exist_ok=True)
 epochs=[];counts={}
 for year in [2010,2015,2020,2025,2026]:
  variants=[]
  for folder,source in [('outputs','Landsat Collection 2'),('outputs_sen2cor','Sentinel-2 Sen2Cor')]:
   base=ROOT/'phase_03'/folder/str(year);meta=base/'provenance.json'
   if meta.exists() and all((base/x).exists() for x in ['surface_reflectance.tif','valid_observation_count.tif']):
    m=json.loads(meta.read_text());variants.append((m.get('coverage_pct',0),base,m,source))
  if not variants:continue
  _,base,m,source=max(variants,key=lambda x:x[0])
  with rasterio.open(base/'surface_reflectance.tif') as src:
   h=900;w=round(h*src.width/src.height);bands=src.read([3,2,1],out_shape=(3,h,w),masked=True)
   rgb=(np.clip((bands.filled(0)-.02)/.28,0,1).transpose(1,2,0)*255).astype('uint8');rgb[np.ma.getmaskarray(bands).any(axis=0)]=[62,72,82]
   Image.fromarray(rgb).save(out/f'previews/{year}.png',optimize=True)
   grid=(str(src.crs),tuple(src.transform),src.width,src.height)
  with rasterio.open(base/'valid_observation_count.tif') as src:count=src.read(1)
  counts[year]=(count,grid)
  epochs.append({'year':year,'source':source,'coverage':m.get('coverage_pct'),'observations':m.get('observations'),'dates':m.get('observation_dates',[]),'preview':f'previews/{year}.png','status':m.get('status','unreviewed'),'approved':m.get('status')=='accepted_full_season_composite','crs':grid[0],'resampling':m.get('resampling','Common 30 m grid'),'availableSources':[v[3] for v in variants]})
 pairs={}
 for i,x in enumerate(epochs):
  for y in epochs[i+1:]:
   ca,ga=counts[x['year']];cb,gb=counts[y['year']]
   if ga!=gb:continue
   inside=(ca!=65535)|(cb!=65535);valid=(ca>=3)&(ca!=65535)&(cb>=3)&(cb!=65535)
   pairs[f"{x['year']}_{y['year']}"]={'commonValidPixelsPct':float(100*valid.sum()/inside.sum()) if inside.any() else None,'gridMatches':True}
 results=[]
 for path in sorted((ROOT/'phase_05/outputs').glob('*/change_summary.json')):
  summary=json.loads(path.read_text())
  # Unreleased analyses are never exposed as approved dashboard metrics.
  if summary.get('headline_release_eligible') is True and summary.get('pair_coverage_gate_pass') is True:results.append({'pair':path.parent.name,'summary':summary})
 phases=[]
 for number in range(1,7):
  path=ROOT/f'phase_{number:02d}/progress.json'
  if path.exists():
   state=json.loads(path.read_text());phases.append({'phase':number,'status':state.get('status','unrecorded')})
 labels=ROOT/'phase_04/reference_labels.csv'
 import csv
 label_count=sum(1 for _ in csv.DictReader(labels.open(newline=''))) if labels.exists() else 0
 data={'asOf':a.as_of,'cities':['Bengaluru','Delhi','Mumbai','Hyderabad','Pune'],'epochs':epochs,'pairs':pairs,'results':results,'phases':phases,'referenceLabels':label_count,'classes':json.loads((ROOT/'phase_01/class_taxonomy.json').read_text())['classes'],'previewNote':'Surface-reflectance previews, common display stretch 0.02–0.30. Grey pixels are excluded or unavailable. These are not land-cover classifications.','aoiNote':'Project-defined Bengaluru study envelope; not a municipal boundary.','previewGrid':{'widthMeters':65820,'crs':'EPSG:32643'}}
 (out/'data.js').write_text('window.PROJECT_DATA = '+json.dumps(data,ensure_ascii=False).replace('<','\\u003c')+';\n',encoding='utf-8')
 print(json.dumps({'epochs':len(epochs),'approvedComparisons':len(results),'referenceLabels':label_count,'output':str(out)}))
if __name__=='__main__':main()
