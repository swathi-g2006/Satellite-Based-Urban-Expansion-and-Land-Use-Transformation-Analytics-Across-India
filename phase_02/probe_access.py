import json, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

root=Path(__file__).resolve().parent
def probe(task):
    label,url=task
    try:
        req=urllib.request.Request(url,headers={'Range':'bytes=0-31','User-Agent':'UrbanExpansionPilot/1.0'})
        with urllib.request.urlopen(req,timeout=25) as response:
            data=response.read(32); final=response.url
            return {'label':label,'requested_url':url,'final_url':final,'status':response.status,'content_type':response.headers.get('Content-Type'),'content_range':response.headers.get('Content-Range'),'is_tiff':data[:4] in [b'II*\x00',b'MM\x00*',b'II+\x00',b'MM\x00+'],'prefix_hex':data[:8].hex()}
    except Exception as e:return {'label':label,'requested_url':url,'error':str(e)}
tasks=[]
for year in [2010,2015,2020,2025,2026]:
    scenes=json.loads((root/f'priority_scenes_{year}.json').read_text())['scenes']
    scene=min(scenes,key=lambda s:s['cloud_cover_scene_pct'])
    tasks.append((str(year)+'_usgs_qa',scene['assets']['qa_pixel']))
tasks.append(('planetary_computer_collection','https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2'))
with ThreadPoolExecutor(max_workers=6) as pool:results=list(pool.map(probe,tasks))
(root/'raster_access_probe.json').write_text(json.dumps(results,indent=2)+'\n')
for r in results:print(json.dumps(r))
