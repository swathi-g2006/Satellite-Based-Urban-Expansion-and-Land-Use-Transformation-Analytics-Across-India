import sys,json,tempfile,contextlib,io
from pathlib import Path
sys.path.insert(0,'phase_05');import change_analysis as ca
import numpy as np,rasterio
from rasterio.transform import from_origin
from pyproj import Transformer
with tempfile.TemporaryDirectory(dir='qa') as td:
 r=Path(td);transform=from_origin(780000,1450000,30,30);before=np.full((10,10),2,'uint8');before.ravel()[:20]=1;after=before.copy();after.ravel()[:2]=2;after.ravel()[20:30]=1;after.ravel()[99]=0
 for name,data in [('before',before),('after',after)]:
  with rasterio.open(r/(name+'.tif'),'w',driver='GTiff',width=10,height=10,count=1,dtype='uint8',crs='EPSG:32643',transform=transform,nodata=0) as dst:dst.write(data,1)
 t=Transformer.from_crs('EPSG:32643','EPSG:4326',always_xy=True);coords=[list(t.transform(x,y)) for x,y in [(780001,1449701),(780299,1449701),(780299,1449999),(780001,1449999),(780001,1449701)]];aoi=r/'aoi.geojson';aoi.write_text(json.dumps({'type':'Polygon','coordinates':[coords]}))
 approval={'approved_for_change_analysis':True,'before_epoch_date':'2020-02-15','after_epoch_date':'2025-02-15','seasonal_compatibility_reviewed':True,'sensor_consistency_reviewed':True,'test_fixture_only':True}
 for key,path in [('before_sha256',r/'before.tif'),('after_sha256',r/'after.tif'),('aoi_sha256',aoi),('taxonomy_sha256',ca.ROOT/'phase_01/class_taxonomy.json')]:approval[key]=ca.digest(path)
 (r/'approval.json').write_text(json.dumps(approval));sys.argv=['change_analysis','--before',str(r/'before.tif'),'--after',str(r/'after.tif'),'--aoi',str(aoi),'--approval',str(r/'approval.json'),'--output',str(r/'out')]
 with contextlib.redirect_stdout(io.StringIO()):ca.main()
 summary=json.loads((r/'out/change_summary.json').read_text())
 with rasterio.open(r/'out/transitions.tif') as src:c=src.read(1)
 assert int((c==0).sum())==1 and int((c==7).sum())==10 and int((c==2).sum())==2
 assert summary['pair_coverage_gate_pass'] and not summary['headline_release_eligible']
 assert abs(sum(map(sum,summary['transition_matrix_km2']))-summary['common_valid_area_km2'])<1e-10
 print('PASS: complete raster pipeline; 99 common pixels, 10 gain, 2 loss, nodata preserved; geodesic matrix accounting balanced.')
