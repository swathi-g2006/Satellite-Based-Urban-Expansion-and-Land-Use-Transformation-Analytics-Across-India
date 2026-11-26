import sys,json,urllib.request,urllib.parse
from pathlib import Path
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R));from preprocess import run
import rasterio
scene=next(s for s in json.loads((R/'additional_scene_candidates.json').read_text())['2026'] if s['id']=='LC09_L2SP_144051_20260103_20260104_02_T1_SR')
p=R.parent/'phase_02/qa_cache'/(scene['id']+'_qa_radsat.tif')
u=scene['assets']['qa_radsat'].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
signed=json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?'+urllib.parse.urlencode({'href':u}),timeout=45))['href']
tmp=p.with_suffix('.repair.tif')
with urllib.request.urlopen(signed,timeout=120) as response:tmp.write_bytes(response.read())
with rasterio.open(tmp) as src:
 for _,window in src.block_windows(1):src.read(1,window=window)
tmp.replace(p);print('QA repaired and fully read',flush=True)
run(R/'manifest_2026.json',R/'outputs/2026')

