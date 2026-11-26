"""Read public STAC metadata only. No raster downloads or paid requests."""
import json
import urllib.parse
import urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from datetime import datetime, timezone
import html

ROOT=Path('phase_02'); ROOT.mkdir(exist_ok=True)
RAW=ROOT/'catalog_responses'; RAW.mkdir(exist_ok=True)
BBOX=[77.3,12.7,77.9,13.3]
YEARS=[2010,2015,2020,2025,2026]
BASE='https://landsatlook.usgs.gov/stac-server'
CUTOFF='2026-11-22'
def write(path,obj):path.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
geom={'type':'Polygon','coordinates':[[[77.3,12.7],[77.9,12.7],[77.9,13.3],[77.3,13.3],[77.3,12.7]]]}
write(ROOT/'bengaluru_screening_aoi.geojson',{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'Bengaluru catalog screening envelope','version':'screening-v1','status':'provisional','boundary_type':'analyst_defined_rectangle','official_boundary':False,'purpose':'metadata feasibility only','coordinate_reference':'OGC CRS84 longitude latitude'},'geometry':geom}]})

def inventory(year):
    end=f'{year}-12-31' if year<2026 else CUTOFF
    params={'collections':'landsat-c2l2-sr','bbox':','.join(map(str,BBOX)), 'datetime':f'{year}-01-01T00:00:00Z/{end}T23:59:59Z','limit':500}
    initial=BASE+'/search?'+urllib.parse.urlencode(params)
    url=initial; features=[]; seen=set(); pages=0
    try:
        while url:
            if url in seen:raise RuntimeError('Repeated pagination URL')
            seen.add(url)
            request=urllib.request.Request(url,headers={'User-Agent':'UrbanExpansionPilot/1.0'})
            with urllib.request.urlopen(request,timeout=30) as response:data=json.load(response)
            pages+=1; write(RAW/f'{year}_page_{pages}.json',data)
            features.extend(data.get('features',[]))
            links=[x for x in data.get('links',[]) if x.get('rel')=='next']
            if links and links[0].get('method','GET')!='GET':raise RuntimeError('Non-GET pagination requires implementation')
            url=urllib.parse.urljoin(url,links[0]['href']) if links else None
            if pages>=30 and url:raise RuntimeError('Pagination safety cap')
        unique={f['id']:f for f in features}
        rows=[]
        for f in unique.values():
            p=f['properties']; date=p.get('datetime') or p.get('start_datetime'); cc=p.get('eo:cloud_cover')
            rows.append({'id':f['id'],'datetime':date,'platform':p.get('platform'),'cloud_cover_scene_pct':cc,'landsat_collection_category':p.get('landsat:collection_category'),'wrs_path':p.get('landsat:wrs_path'),'wrs_row':p.get('landsat:wrs_row'),'bbox':f.get('bbox'),'assets':{k:v.get('href') for k,v in f.get('assets',{}).items()}})
        rows.sort(key=lambda r:(r['datetime'] or '',r['id']))
        write(ROOT/f'scenes_{year}.json',rows)
        spring=[r for r in rows if r['datetime'] and 1<=int(r['datetime'][5:7])<=3]
        return {'year':year,'status':'catalog_query_complete','query_url':initial,'query_end':end,'retrieved_at_utc':datetime.now(timezone.utc).isoformat(),'catalog_scene_count':len(rows),'platform_counts':dict(Counter(r['platform'] for r in rows)),'jan_mar_scene_count':len(spring),'jan_mar_scene_cloud_le_20_count':sum(isinstance(r['cloud_cover_scene_pct'],(int,float)) and r['cloud_cover_scene_pct']<=20 for r in spring),'dates_jan_mar':sorted({r['datetime'][:10] for r in spring}),'pixel_valid_coverage':None,'release_feasibility':'not_assessed_pixel_QA_required'}
    except Exception as exc:
        return {'year':year,'status':'query_failed','error':str(exc),'query_url':initial,'partial_records':len(features),'release_feasibility':'unknown'}

with ThreadPoolExecutor(max_workers=5) as pool:results=list(pool.map(inventory,YEARS))
summary={'city':'Bengaluru','scope':'catalog metadata feasibility, not imagery or pixel validation','screening_bbox_crs84':BBOX,'aoi_status':'provisional_not_municipal_boundary','season_proposal':'January 1 through March 31 within each benchmark year','season_status':'candidate_not_approved','project_as_of_date':CUTOFF,'collection':'landsat-c2l2-sr','results':results,'limitations':['Scene cloud percentage is scene-wide, not AOI clear coverage.','Intersecting scenes may cover only part of the envelope.','Multiple scenes on one date do not equal independent pixel observations.','Catalog metadata existence does not prove raster accessibility or acceptable quality.','For 2026 search is capped at project as-of date; missing future metadata cannot be inferred.','No credentials, imagery downloads or paid processing used.']}
write(ROOT/'bengaluru_feasibility.json',summary)
rows=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [r['year'],r['status'],r.get('catalog_scene_count','unknown'),r.get('jan_mar_scene_count','unknown'),r.get('jan_mar_scene_cloud_le_20_count','unknown'),r.get('platform_counts',{}),r.get('error','')])+'</tr>' for r in results)
report='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Bengaluru imagery feasibility</title><style>body{font:16px/1.55 system-ui;max-width:1100px;margin:48px auto;padding:0 24px;color:#17212b}h1{font-size:30px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #cbd5df;padding:10px;text-align:left}th{background:#eef2f5}code{background:#eef2f5}a{color:#075c9c}</style><h1>Bengaluru imagery feasibility</h1><p>Project as of 22 November 2026. Public USGS catalog metadata only. Pixel coverage and final epoch suitability remain unverified.</p><h2>Study envelope</h2><p>Provisional rectangle in longitude and latitude: west 77.3, south 12.7, east 77.9, north 13.3. This analyst-defined envelope supports catalog screening and is not an official city boundary. Freeze the final study geometry before calculating areas.</p><h2>Catalog findings</h2><table><tr><th>Year</th><th>Query status</th><th>All scenes</th><th>Jan to Mar scenes</th><th>Jan to Mar scene cloud at most 20 percent</th><th>Platforms</th><th>Error</th></tr>'''+rows+'''</table><p>Counts include spatially intersecting catalog records. They do not measure clear pixels, area coverage or independent valid observations. Scene cloud screening is only a prioritization aid.</p><h2>Proposed analysis</h2><p>Compare January to March within each benchmark year, subject to pixel quality and seasonal suitability. Use 2010 to 2015, 2015 to 2020, 2020 to 2025, and 2025 to 2026 as adjacent comparisons, plus 2010 to 2026 for the full period. Annualize by the actual epoch interval; the final comparison is one year rather than five.</p><h2>Next checks</h2><ol><li>Choose a fixed final AOI and record source, version and geometry checksum.</li><li>Check raster access and licensing before downloading or selecting a processing service.</li><li>Mask cloud, shadow, saturation and Landsat 7 scan-line gaps; count valid observations per pixel.</li><li>Measure at least 90 percent common valid coverage, and assess whether three valid observations per composite pixel is feasible.</li><li>Harmonize sensor-specific bands and preprocessing, then validate cross-sensor change independently.</li><li>Label 2026 provisional if a completed comparable window fails quality gates.</li></ol><h2>Evidence</h2><p>Full request URLs, retrieval timestamps and machine-readable summaries are stored in <code>bengaluru_feasibility.json</code>. Original STAC responses are retained in <code>catalog_responses</code>; scene manifests are stored per year.</p><p><a href="https://www.usgs.gov/landsat-missions/spatiotemporal-asset-catalog-stac">USGS STAC documentation</a> · <a href="https://landsatlook.usgs.gov/stac-server/">USGS public catalog</a> · <a href="https://www.usgs.gov/landsat-missions/landsat-7">Landsat 7 gap information</a></p></html>'''
(ROOT/'Bengaluru_Feasibility_Report.html').write_text(report,encoding='utf-8')
for r in results:print(json.dumps({k:v for k,v in r.items() if k not in ['query_url','dates_jan_mar']}))
