"""Build matched natural-colour images directly from downloaded Landsat composites."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.runtime/geospatial'))
import numpy as np,rasterio
from PIL import Image
out=ROOT/'phase_06/dist/year-comparison';out.mkdir(exist_ok=True)
meta={};grid=None
for year in [2015,2026]:
    base=ROOT/f'phase_03/outputs/{year}'
    with rasterio.open(base/'surface_reflectance.tif') as src:
        current=(src.crs,src.transform,src.width,src.height)
        if grid is not None:assert current==grid,'Comparison grids must match'
        grid=current
        a=src.read([3,2,1],masked=True)
        good=~np.ma.getmaskarray(a).any(axis=0)
        rgb=np.clip((a.filled(0).transpose(1,2,0)-.02)/.28,0,1)**.9
        rgba=np.zeros((*good.shape,4),dtype='uint8');rgba[:,:,:3]=(rgb*255).astype('uint8');rgba[:,:,3]=good*255
        Image.fromarray(rgba).save(out/f'{year}.png')
    m=json.loads((base/'provenance.json').read_text())
    meta[str(year)]={'year':year,'coverage':m['coverage_pct'],'dates':m['observation_dates'],'source':'Landsat Collection 2 surface reflectance','image':f'year-comparison/{year}.png'}
meta['note']='Both images use the identical grid, extent, RGB band order and display stretch (0.02–0.30 reflectance; gamma 0.9). Unavailable pixels remain transparent. Appearance differences alone do not establish land-cover change.'
(out/'metadata.json').write_text(json.dumps(meta,indent=2))
print('Built aligned 2015 and 2026 natural-colour images',grid[2:])
