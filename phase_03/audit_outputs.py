"""Audit epoch output structure and validity without claiming scientific acceptance."""
import sys,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent;W=R.parent;sys.path.insert(0,str(W/'.runtime/geospatial'))
import rasterio,numpy as np
records=[]
for year in [2010,2015,2020,2025,2026]:
 out=R/'outputs'/str(year);p=out/'provenance.json';meta=json.loads(p.read_text());checks=[];ref=None
 for name,bands in [('surface_reflectance.tif',6),('spectral_indices.tif',3),('valid_observation_count.tif',1)]:
  with rasterio.open(out/name) as src:
   grid=(str(src.crs),tuple(src.transform),src.width,src.height)
   if ref is None:ref=grid
   finite=True;valid=0
   for _,window in src.block_windows(1):
    a=src.read(window=window,masked=True);finite &= bool(np.isfinite(a.compressed()).all());valid+=int(a.count())
   checks.append({'file':name,'bands_correct':src.count==bands,'grid_matches':grid==ref,'valid_values_finite':finite,'valid_band_values':valid,'nodata':src.nodata})
 manifest=R/f'manifest_{year}.json'
 matches=meta['manifest_sha256']==hashlib.sha256(manifest.read_bytes()).hexdigest()
 records.append({'year':year,'checks':checks,'manifest_matches_output':matches,'coverage_pct':meta['coverage_pct'],'coverage_gate_pass':meta['coverage_gate_pass'],'scientific_acceptance':'pending harmonization and visual review'})
 print(year,'audited',flush=True)
(R/'raster_quality_audit.json').write_text(json.dumps(records,indent=2)+'\n')
