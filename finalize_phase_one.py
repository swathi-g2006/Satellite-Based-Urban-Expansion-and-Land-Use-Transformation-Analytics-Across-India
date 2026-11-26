"""Freeze the Phase 1 implementation baseline under delegated scope authority."""
from pathlib import Path
import json, hashlib

exec(compile(Path('build_documents.py').read_text(encoding='utf-8').split('brd=start(',1)[0], 'document_helpers', 'exec'))
root=Path('phase_01')
def read(name):return json.loads((root/name).read_text(encoding='utf-8'))
def save(name,value):(root/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')

boundary={'type':'FeatureCollection','features':[{'type':'Feature','properties':{'aoi_id':'bengaluru-study-v1','name':'Bengaluru fixed study envelope','boundary_version':'1.0','boundary_type':'project_defined_rectangle','official_administrative_boundary':False,'selection_basis':'Fixed Bengaluru and surrounding study envelope selected under user instruction to complete Phase 1','bbox_crs84':[77.3,12.7,77.9,13.3],'applies_to_years':[2010,2015,2020,2025,2026]},'geometry':{'type':'Polygon','coordinates':[[[77.3,12.7],[77.9,12.7],[77.9,13.3],[77.3,13.3],[77.3,12.7]]]}}]}
save('bengaluru_study_aoi_v1.geojson',boundary)
digest=hashlib.sha256((root/'bengaluru_study_aoi_v1.geojson').read_bytes()).hexdigest()
classes=[
 {'code':1,'id':'built_up','definition':'Constructed or impervious cover including buildings, paved roads and paved yards; exclude unbuilt exposed construction soil.'},
 {'code':2,'id':'cropland','definition':'Cultivated or managed crop land supported by dated seasonal evidence; include fallow cropland only with documented cultivation history.'},
 {'code':3,'id':'woody_vegetation','definition':'Tree or shrub dominated cover; include woody plantations consistently across epochs.'},
 {'code':4,'id':'other_vegetation','definition':'Non-woody vegetation not identified as cropland, including grass and herbaceous cover.'},
 {'code':5,'id':'water','definition':'Observable open surface water during the composite window; exclude cloud shadow and use the same seasonal rule each year.'},
 {'code':6,'id':'bare_ground','definition':'Exposed soil, sand or rock not supported as fallow cropland; include unbuilt construction earth.'}
]
save('class_taxonomy.json',{'version':'1.0','classes':classes,'nodata_code':0,'uncertain_reference_label':None,'mixed_pixel_rule':'Use a class only when at least 60 percent of the reference unit supports it; otherwise label reference uncertain, retain its frequency and adjudicate or report separately without silently discarding it. Model pixels retain predicted class and a separate quality flag.','reference_label_precedence':'water; built_up; evidence-supported cropland; woody vegetation; other vegetation; bare ground, subject to dominant cover and evidence','unknown_or_out_of_taxonomy_rule':'Flag for adjudication; never force snow, ice or unsupported cover into a class.'})
config=read('study_config.json')
config.update(status='complete',baseline_status='frozen_implementation_baseline',baseline_version='1.0',completed_on='2026-11-22')
config['acceptance']={'basis':'User instructed completion of remaining Phase 1 work; implementation choices finalized under that delegation','type':'project planning baseline','does_not_imply':'Independent scientific validation, institutional signoff, procurement approval or accepted model performance'}
config['epochs']['approved_years']=[2010,2015,2020,2025,2026]
config['epochs']['status']='in_scope_pixel_suitability_to_be_tested_in_phase_2'
config['epochs']['seasonal_windows']['Bengaluru']['status']='baseline_january_march_subject_to_quality_gates'
config['geospatial'].update(boundary_source='Project defined fixed rectangle in OGC CRS84',boundary_version='1.0',aoi_files=['phase_01/bengaluru_study_aoi_v1.geojson'],boundary_sha256=digest,area_method='Geodesic WGS84 pixel areas; reporting km2',grid_crs='EPSG:32643',grid_resolution_m=30,grid_alignment='Pixel edges at integer multiples of 30 metres in EPSG:32643; snap all epochs to one frozen extent')
config['quality_gates']=config.pop('proposed_quality_gates',config.get('quality_gates'))
config['quality_gates']['min_valid_observations_per_pixel']=3
config['quality_gates']['gate_scope']='Per city and epoch; pairwise common footprint for changes. Any failure blocks ordinary release.'
config['named_owners']={'sponsor_and_product_owner':'Project requester','implementation_and_data_steward':'Codex in this project workspace','acceptance_owner':'Project requester','validation_accountability':'Project requester; arrange independent reference review before publication'}
config['processing_provider']='Local metadata-first development; raster platform decision after access and cost benchmark'
config['budget']={'phase_1_external_spend':0,'paid_services_authorized':False,'phase_2_rule':'No paid provider or requester-pays raster access without explicit budget authorization'}
config['phase_2_handoff']=['Verify raster access without billable requests','Measure January to March pixel coverage and valid observations on frozen AOI','Prepare dated independent reference evidence and probability sampling plan','Benchmark runtime storage and cost before expanding to other cities','Define remaining city AOIs under the same fixed geometry policy']
save('study_config.json',config)
decisions=read('decisions.json')
resolutions={
 'D-01':'Bengaluru first, then Delhi, Mumbai, Hyderabad and Pune; user confirmed.',
 'D-02':'2010, 2015, 2020, 2025 and 2026 are in scope; pixel feasibility is a Phase 2 gate, not an assumed result.',
 'D-03':'Freeze project-defined Bengaluru rectangle [77.3,12.7,77.9,13.3] for every epoch; no municipal boundary claim. Other city geometries are Phase 2 expansion tasks.',
 'D-04':'Use January 1 through March 31 within each Bengaluru epoch. Failed coverage triggers documented window change and recomputation of all affected comparisons.',
 'D-05':'Use dated independent reference labels and stratified probability sampling across class and change strata. Begin with 50 reference units per class and city-epoch, then size to precision; retain sample weights and spatial separation from training. Acquire and review evidence in Phase 2.',
 'D-06':'Local metadata-first work with zero external paid spend. Choose raster processing platform after access and cost benchmark; paid services require budget authorization.',
 'D-07':'Requester owns scope and acceptance and is accountable for independent validation review; Codex owns implementation and workspace data stewardship. No external reviewer appointment is implied.',
 'D-08':'Baseline gates: overall accuracy 85 percent; built-up precision and recall 85 percent; gain precision and recall 80 percent; valid coverage 90 percent; minimum three valid observations per composite pixel.'}
for x in decisions:x.update(status='Resolved for Phase 1',resolution=resolutions[x['id']],resolved_on='2026-11-22')
save('decisions.json',decisions)
requirements=read('requirements.json')
for x in requirements:x['status']='Baselined for implementation'
save('requirements.json',requirements)
milestones=read('milestones.json')
for x in milestones:x['status']='Complete as planning deliverable'
save('milestones.json',milestones)
handoff=[('P2-01','Raster access and cost','Codex','Verify read access and avoid billable access until budget exists.'),('P2-02','Pixel QA feasibility','Codex','Measure clear AOI coverage and counts for every epoch; no gap-filling presented as observed data.'),('P2-03','Reference evidence','Requester accountable; Codex prepares','Identify dated independent labels, adjudication approach and sample sizes.'),('P2-04','Independent release review','Requester','Arrange independent reviewer before product publication; no self-certified independent accuracy.'),('P2-05','Expansion geometries and schedule','Codex with requester acceptance','Freeze four remaining city AOIs and revise estimate for 25 city-epoch outputs.')]
save('phase_02_handoff.json',[dict(zip(['id','task','owner','exit_condition'],r),status='Not complete') for r in handoff])
save('completion_record.json',{'phase':1,'status':'complete','date':'2026-11-22','scope':'Requirements and planning baseline only','authority':config['acceptance'],'checks':{'boundary_frozen':True,'classes_defined':True,'quality_gates_defined':True,'working_responsibilities_assigned':True,'decisions_resolved_or_assigned_to_next_phase':True},'boundary_sha256':digest,'handoff':'phase_01/phase_02_handoff.json','supersedes':'Earlier draft scope assumptions including the three-epoch BRD and PRD baseline'})

d=start('Phase One Scope and Requirements','Phase 1 is complete as a planning baseline. The project will start with Bengaluru, then expand to Delhi, Mumbai, Hyderabad and Pune across 2010, 2015, 2020, 2025 and 2026. The user instruction to complete Phase 1 delegates routine scope choices; this record does not claim independent validation or institutional signoff. This version supersedes earlier draft assumptions about three epochs.')
d.paragraphs[2].text='Version 1.0 | 22 November 2026 | Frozen implementation baseline'
h(d,'1 Fixed study scope')
table(d,['Dimension','Final baseline'],[('Pilot','Five cities, Bengaluru first. Five epochs per city; 25 city-epoch classifications subject to data suitability.'),('Bengaluru AOI','Project-defined rectangle: west 77.3, south 12.7, east 77.9, north 13.3 degrees. Freeze across all epochs; not an official municipal boundary.'),('Observation window','January 1 to March 31 within each Bengaluru benchmark year. The 2026 window is complete; pixel suitability remains a Phase 2 check.'),('Grid and areas','30 m EPSG:32643 grid, common pixel alignment and extent; geodesic WGS84 area totals in km2.'),('Outputs','Land-cover maps, built-up gain and loss, growth rates, transition matrices, dashboard and reproducible exports.')])
h(d,'2 Boundary governance','Use bengaluru_study_aoi_v1.geojson as the authoritative pilot geometry. SHA256: '+digest+'. Any extent change creates a new AOI version and requires recomputation of all compared epochs. Administrative summaries require separate attributed overlays and must not describe the study envelope as a municipal jurisdiction.')
h(d,'3 Exclusions','Exclude ownership, individual identification, legal enforcement, causal attribution and growth forecasts. Residential, commercial and industrial land use requires additional evidence. Satellite classification reports observable cover.')

page(d,'Requirements and acceptance scenarios')
table(d,['ID','Capability','Requirement'],[(r['id'],r['capability'],r['requirement']) for r in requirements])
h(d,'Planner acceptance scenario','Select a city and two compatible epochs, inspect synchronized maps and coverage indicators, identify an area of built-up gain and export an evidence package. Exported values agree with displayed rounding and include release, dates, boundary, grid and source metadata.')
h(d,'Analyst and reviewer acceptance scenario','Create a candidate result, inspect independent quality evidence and publish only after release gates pass or an explicit exception is recorded. Planner access excludes drafts. Missing observations never become zero change.')

page(d,'Class definitions and release gates')
table(d,['Code','Class','Definition'],[(str(c['code']),c['id'].replace('_',' '),c['definition']) for c in classes])
p(d,'No-data uses code 0. For reference units, require at least 60 percent dominant cover; uncertain units must be recorded and adjudicated or reported separately. Do not silently remove ambiguous cases. Keep confidence flags separate from thematic classes.')
table(d,['Gate','Required threshold'],[('Classification','Overall accuracy at least 85 percent; built-up precision and recall each at least 85 percent per city-epoch.'),('Change detection','Built-up gain precision and recall each at least 80 percent per city comparison.'),('Coverage','At least 90 percent valid AOI per epoch and per pairwise common valid footprint; at least three valid observations per composite pixel.'),('Evaluation','Independent stratified probability sample, class metrics, sample counts, sampling weights and 95 percent intervals.'),('Consistency','Transition total equals common valid area; gain minus loss equals net change; zero baseline gives undefined percentage rate.')])

page(d,'Ownership and decision closure')
table(d,['Responsibility','Assigned owner','Boundary of responsibility'],[('Scope and acceptance','Project requester','Own business choices, priorities and final result acceptance.'),('Implementation and GIS stewardship','Codex in this workspace','Maintain code, geometry, metadata, reproducibility and technical checks.'),('Validation accountability','Project requester','Arrange independent reference review before publication; no reviewer appointment is implied.'),('Costs and procurement','Project requester','Authorize any paid services; baseline permits zero external paid spend.')])
h(d,'Closed planning decisions')
bullets(d,[resolutions[k] for k in ['D-01','D-02','D-03','D-04']])
h(d,'Validation and platform decisions','Thresholds are requirements, not measured achievements. Failed gates block ordinary publication; approved exceptions remain visible. Training, tuning and independent assessment use separate evidence. Begin planning at 50 independent reference units per class per city-epoch and refine by precision and prevalence. Acquire dated labels and arrange independent review in Phase 2. Select raster infrastructure after access and cost benchmarks.')
h(d,'Acceptance basis','The requester instructed completion of the remaining Phase 1 work on 22 November 2026. Routine implementation choices are frozen under that delegation. This is a project planning baseline, not a fabricated signature, external certification or approval of results that have not been produced.')

page(d,'Completion and Phase Two handoff')
table(d,['Phase One check','Result'],[('Cities and requested years','Complete'),('Bengaluru study boundary and version','Complete'),('Class definitions and quality targets','Complete'),('Working ownership and acceptance responsibility','Complete'),('Requirements and decision registers','Complete'),('Next-phase tasks and release conditions','Complete')])
h(d,'Outstanding implementation work assigned to Phase Two')
table(d,['ID','Task','Owner'],[(r[0],r[1],r[2]) for r in handoff])
h(d,'Existing feasibility evidence','The saved USGS metadata inventory contains 374 intersecting scene records across the five requested years. January to March has candidate scenes for every year. Scene cloud percentages do not establish pixel-valid coverage. No raster suitability or accuracy result is claimed.')
h(d,'Schedule and change control','The earlier 12-week estimate must be reviewed after reference-label effort and processing costs are measured for the expanded 25-output scope. Changes to AOI, epoch windows, taxonomy or quality gates create a versioned change record; publish no comparisons across incompatible definitions.')
h(d,'Completion record','Phase 1 status: complete. Baseline version: 1.0. Completion date: 22 November 2026. Next delivery: Phase 2 pixel feasibility and reference-data plan. Independent validation and product acceptance remain future execution gates.')
d.save(root/'Phase_01_Scope_and_Requirements.docx')
assert all(x['status']=='Resolved for Phase 1' for x in read('decisions.json'))
assert len(boundary['features'][0]['geometry']['coordinates'][0])==5
assert config['geospatial']['boundary_sha256']==hashlib.sha256((root/'bengaluru_study_aoi_v1.geojson').read_bytes()).hexdigest()
for f in root.glob('*.json'):json.loads(f.read_text(encoding='utf-8'))
print('Phase 1 baseline finalized; geometry checksum and registers verified')
