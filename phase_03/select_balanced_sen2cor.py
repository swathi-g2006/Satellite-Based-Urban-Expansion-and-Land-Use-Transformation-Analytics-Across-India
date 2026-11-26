import sys,json,itertools
from pathlib import Path
R=Path('phase_03');sys.path.insert(0,'.runtime/geospatial');import rasterio,numpy as np
lut=np.array([int(i).bit_count() for i in range(256)],dtype='uint8');result={}
for y in [2025,2026]:
 with rasterio.open(R/f'outputs/{y}/valid_observation_count.tif') as s:inside=s.read(1)!=65535
 daily={}
 for f in json.load(open(R/f'sen2cor_{y}.json'))['features']:
  folder=R/'sen2cor_staged'/f['id']
  with rasterio.open(folder/'SCL.tif') as s:q=s.read(1)
  with rasterio.open(folder/'AOT.tif') as s:a=s.read(1)
  v=np.isin(q,[4,5,6])&(a>0)&(a<=300)&inside;d=f['properties']['datetime'][:10]
  if d not in daily:daily[d]=v
  else:daily[d]|=v
 packed={d:np.packbits(v) for d,v in daily.items()};groups=[[d for d in daily if int(d[5:7])==m] for m in [1,2,3]];best=None
 for dates in itertools.product(*groups):
  count=int(lut[packed[dates[0]]&packed[dates[1]]&packed[dates[2]]].sum())
  if best is None or count>best[0]:best=(count,dates)
 result[str(y)]={'dates':list(best[1]),'three_date_quality_upper_bound_pct':100*best[0]/inside.sum(),'method':'One acquisition date from each month January, February and March; maximum common quality coverage at SCL 4/5/6 and AOT <= 0.30.'};print(y,result[str(y)],flush=True)
(R/'balanced_sen2cor_selection.json').write_text(json.dumps(result,indent=2)+'\n')
