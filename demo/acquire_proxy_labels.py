"""Acquire mapped-label proxies; never treat them as independent reference truth."""
import sys,json,urllib.request,urllib.parse,time,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import rasterio,numpy as np
from rasterio.transform import from_origin
G=json.loads((ROOT/'phase_02/pixel_coverage_results.json').read_text())['grid'];target=from_origin(G['bounds'][0],G['bounds'][3],30,30);out=ROOT/'demo/proxy_labels';out.mkdir(parents=True,exist_ok=True)
for y in [2020,2021]:
 item=json.loads((ROOT/f'phase_02/worldcover_{y}_catalog.json').read_text())['features'][0];dest=out/f'worldcover_{y}_30m.tif'
 if not dest.exists():
  bounds=','.join(map(str,G['bounds']));params={'collection':'esa-worldcover','item':item['id'],'assets':'map','coord_crs':G['crs'],'dst_crs':G['crs'],'nodata':0,'return_mask':'false','unscale':'false','resampling':'mode','reproject':'mode','max_size':4096}
  for attempt in range(6):
   try:
    url=f"https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/{bounds}/{G['width']}x{G['height']}.tif?"+urllib.parse.urlencode(params)+'&attempt='+str(time.time_ns())
    with urllib.request.urlopen(url,timeout=150) as r:data=r.read(15000001);expected=r.headers.get('Content-Length')
    if len(data)>15000000 or (expected and len(data)!=int(expected)):raise ValueError('Truncated proxy crop')
    with rasterio.MemoryFile(data) as memory:
     with memory.open() as s:
      if s.count!=1 or str(s.crs)!=G['crs'] or not np.allclose(tuple(s.bounds),G['bounds'],atol=.01):raise ValueError('Proxy extent or CRS mismatch')
      values=s.read(1)
      if s.shape!=(G['height'],G['width']) or s.transform!=target:
       from rasterio.warp import reproject
       from rasterio.enums import Resampling
       aligned=np.zeros((G['height'],G['width']),'uint8');reproject(values,aligned,src_transform=s.transform,src_crs=s.crs,dst_transform=target,dst_crs=G['crs'],src_nodata=0,dst_nodata=0,resampling=Resampling.nearest);values=aligned
    if not set(np.unique(values)).issubset({0,10,20,30,40,50,60,70,80,90,95,100}):raise ValueError('Unexpected WorldCover codes')
    tmp=dest.with_suffix('.tmp.tif')
    with rasterio.open(tmp,'w',driver='GTiff',width=G['width'],height=G['height'],crs=G['crs'],transform=target,count=1,dtype='uint8',nodata=0,compress='deflate') as dst:dst.write(values,1)
    tmp.replace(dest);break
   except Exception as e:
    print('PROXY RETRY',y,attempt+1,type(e).__name__,str(e),flush=True)
    if attempt==5:raise
    time.sleep(min(2**attempt,16))
 print('PROXY ACQUIRED',y,flush=True)
mapping={10:3,20:3,30:4,40:2,50:1,60:6,80:5};arrays=[]
for y in [2020,2021]:
 with rasterio.open(out/f'worldcover_{y}_30m.tif') as s:a=s.read(1);profile=s.profile
 b=np.zeros(a.shape,'uint8')
 for source,targetcode in mapping.items():b[a==source]=targetcode
 arrays.append(b)
agreement=np.where((arrays[0]==arrays[1])&(arrays[0]>0),arrays[0],0).astype('uint8');profile.update(dtype='uint8',nodata=0)
with rasterio.open(out/'agreement_proxy_labels.tif','w',**profile) as dst:dst.write(agreement,1)
meta={'source':'ESA WorldCover 2020 v100 and 2021 v200','license':'CC-BY-4.0','attribution':'ESA WorldCover project 2020/2021; contains modified Copernicus Sentinel data processed by ESA WorldCover consortium','url':'https://esa-worldcover.org/en/data-access','mapping':mapping,'class_counts':{str(k):int((agreement==k).sum()) for k in range(1,7)},'interpretation':'Agreement after six-class crosswalk is used as machine-generated training labels, not verified unchanged land or independent reference truth','exclusions':'Snow/ice, wetlands, mangroves, moss/lichen, nodata and disagreeing classes excluded','resampling':'Server-side mode aggregation (2048px crop cap, approximately 32m), followed by nearest categorical alignment to the frozen 30m grid; no added spatial detail','proxy_sha256':hashlib.sha256((out/'agreement_proxy_labels.tif').read_bytes()).hexdigest()};(out/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta,indent=2))
