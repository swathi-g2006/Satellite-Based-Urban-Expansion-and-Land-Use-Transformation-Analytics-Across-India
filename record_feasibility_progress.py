import json
from pathlib import Path

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
summary=read('phase_02/bengaluru_feasibility.json')
assert all(r['status']=='catalog_query_complete' for r in summary['results'])
assert len(summary['results'])==5
for r in summary['results']:
    scenes=read(f"phase_02/scenes_{r['year']}.json")
    assert len(scenes)==r['catalog_scene_count']
    assert len({x['id'] for x in scenes})==len(scenes)
    for x in scenes:
        assert x['datetime'][:10]<=r['query_end']
    preferred=['LANDSAT_5'] if r['year']==2010 else ['LANDSAT_8','LANDSAT_9']
    candidates=[x for x in scenes if x['platform'] in preferred and 1<=int(x['datetime'][5:7])<=3 and isinstance(x['cloud_cover_scene_pct'],(int,float)) and x['cloud_cover_scene_pct']<=20]
    write(f"phase_02/priority_scenes_{r['year']}.json",{'status':'metadata_screened_not_pixel_validated','platform_rule':preferred,'cloud_rule':'scene cloud at most 20 percent','season':'January through March','scenes':candidates})
config=read('phase_01/study_config.json')
config['epochs']['status']='requested_by_user_catalog_presence_verified_pixel_coverage_pending'
config['epochs']['seasonal_windows']={'Bengaluru':{'start_month_day':'01-01','end_month_day':'03-31','status':'candidate_pending_pixel_validation'}}
config['geospatial']['screening_aoi']={'file':'phase_02/bengaluru_screening_aoi.geojson','bbox_crs84':summary['screening_bbox_crs84'],'status':'provisional_metadata_screening_only'}
config['feasibility_evidence']='phase_02/bengaluru_feasibility.json'
write('phase_01/study_config.json',config)
decisions=read('phase_01/decisions.json')
for d in decisions:
    if d['id']=='D-02':d['status']='Requested by user; Bengaluru catalog presence verified; pixel coverage pending'
    if d['id']=='D-03':d['proposal']='Provisional screening rectangle [77.3,12.7,77.9,13.3]; final fixed AOI and boundary source remain open'
    if d['id']=='D-04':d['proposal']='Bengaluru January to March candidate; metadata available across all five epochs; pixel validation pending'
write('phase_01/decisions.json',decisions)
write('phase_02/progress.json',{'as_of':'2026-11-22','completed':['Bengaluru screening geometry created','Five annual USGS STAC queries completed with pagination','Original metadata responses and scene manifests saved','Candidate January to March scenes prioritized by sensor and scene cloud','Phase 1 study configuration and decision register updated'],'not_completed':['Final AOI selection','Raster access verification','Pixel QA and valid observation counts','Class labeling and model validation'],'next_step':'Verify priority raster asset access; assess pixel coverage after finalizing study geometry','phase_1_status':'in_progress_pending_scope_review','phase_2_status':'metadata_feasibility_started'})
print('Validated 374 unique annual scene records; updated configuration and decisions')
print('Priority scene counts:',{str(y):len(read(f'phase_02/priority_scenes_{y}.json')['scenes']) for y in [2010,2015,2020,2025,2026]})
