import json,urllib.request,urllib.parse
from pathlib import Path
R=Path(__file__).resolve().parent
token=None;results=[]
for year in [2010,2015,2020,2025,2026]:
 scenes=json.loads((R/f'priority_scenes_{year}.json').read_text())['scenes']
 s=min(scenes,key=lambda x:(x['wrs_path']!='144',x['cloud_cover_scene_pct']))
 for key in ['blue','green','red','nir08','swir16','swir22']:
  public=s['assets'][key].replace('https://landsatlook.usgs.gov/data/collection02/','https://landsateuwest.blob.core.windows.net/landsat-c2/')
  result={'year':year,'scene_id':s['id'],'band':key,'public_url':public}
  try:
   if token is None:
    signed=json.load(urllib.request.urlopen('https://planetarycomputer.microsoft.com/api/sas/v1/sign?'+urllib.parse.urlencode({'href':public}),timeout=20))['href']
    token=urllib.parse.urlsplit(signed).query
    assert urllib.parse.parse_qs(token).get('sr')==['c']
   req=urllib.request.Request(public+'?'+token,headers={'Range':'bytes=0-31'})
   with urllib.request.urlopen(req,timeout=25) as response:
    b=response.read(32);result.update(http_status=response.status,is_tiff=b[:4] in [b'II*\x00',b'MM\x00*',b'II+\x00',b'MM\x00+'],content_range=response.headers.get('Content-Range'))
  except Exception as exc:result['error']=str(exc)
  results.append(result)
 print(year,'verified reflectance headers',sum(x.get('is_tiff',False) for x in results if x['year']==year),'of 6',flush=True)
(R/'reflectance_access_probe.json').write_text(json.dumps(results,indent=2)+'\n')
