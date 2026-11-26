from pathlib import Path
import json

# Reuse the document formatting helpers without running the BRD and PRD builders.
helpers = Path('build_documents.py').read_text(encoding='utf-8').split("brd=start(", 1)[0]
exec(compile(helpers, 'build_documents.py', 'exec'))
root=Path('phase_01'); root.mkdir(exist_ok=True)

requirements=[
 ('P1-01','BR-01','Study selection','Select a versioned AOI and two compatible epochs.','Boundary, grid, class schema and seasonal compatibility checked before comparison.'),
 ('P1-02','BR-02','Classification','Classify the six approved observable land cover classes.','Each supported city and epoch has a classification and independent quality report.'),
 ('P1-03','BR-02','Change analytics','Calculate built-up gain, loss, net growth, rates and class transitions.','Matrix totals equal common valid area; zero baseline yields undefined percentage growth.'),
 ('P1-04','BR-03','Quality visibility','Display coverage, no-data, accuracy and limitations.','Cloud gaps are distinct from unchanged areas; low coverage is flagged.'),
 ('P1-05','BR-04','Map exploration','Provide synchronized comparison maps, legends, filters and metrics.','Planner can complete one comparison and locate a growth area without assistance.'),
 ('P1-06','BR-04','Exports','Export CSV, GeoTIFF, GeoJSON where relevant and a summary report.','Exported values match UI rounding and include sources, dates, units and release ID.'),
 ('P1-07','BR-05','Reproducibility','Version inputs, boundaries, parameters, model, code and outputs.','A published result can be traced to its complete processing configuration.'),
 ('P1-08','BR-06','Review and access','Protect drafts and publish only reviewed outputs.','Planner cannot retrieve drafts; approval and exceptions are recorded.'),
 ('P1-09','BR-06','Job controls','Expose job states, retry, cancellation and cost limits.','Retries retain history and do not duplicate releases; oversize requests are controlled.'),
 ('P1-10','BR-07','Pilot expansion','Reuse the validated workflow for five cities.','Each city independently passes release gates or has an approved visible exception.')
]
decisions=[
 ('D-01','First city and remaining pilot cities','User or sponsor','Bengaluru first; Delhi, Mumbai, Hyderabad and Pune next','Before AOI acquisition','Confirmed by user'),
 ('D-02','Benchmark years','User or product owner','2010, 2015, 2020, 2025 and 2026 as separate epochs; 2026 subject to seasonal coverage','Before imagery inventory','Requested by user; coverage pending'),
 ('D-03','AOI extent and boundary source','Product owner and GIS steward','One frozen approved city plus peri-urban boundary per city; source and extent to be selected','Before composites','Open'),
 ('D-04','Seasonal windows','Remote sensing lead','Choose a consistent window per city after coverage and phenology review','Before composites','Open'),
 ('D-05','Reference evidence and sample design','Validation reviewer','Independent spatially separated labels with dated evidence','Before model assessment','Open'),
 ('D-06','Budget and processing platform','Sponsor and engineering lead','Set compute, storage and per-city limits after feasibility benchmark','Before paid services or bulk processing','Open'),
 ('D-07','Named owners and acceptance reviewers','User or sponsor','Assign product, GIS, remote sensing, engineering and review owners','Before Phase 1 signoff','Open'),
 ('D-08','Quality and coverage thresholds','Product owner and validation reviewer','85% overall accuracy; 85% built-up precision and recall; 80% gain precision and recall; 90% valid coverage','Before assessment design','Open')
]
milestones=[
 ('M1','Day 1','Establish requirements and scope','Prepared for review'),
 ('M2','Days 2 to 3','Confirm cities, years, boundary approach and owners','Pending decisions'),
 ('M3','Days 3 to 4','Review class definitions, quality targets and validation approach','Pending domain review'),
 ('M4','Day 5','Accept Phase 1 baseline and hand off dataset inventory tasks','Pending review')
]
config={
 'project':'Satellite-Based Urban Expansion and Land-Use Transformation Analytics Across India',
 'phase':1,'status':'in_progress','baseline_status':'proposed_not_approved','created_on':'2026-11-22',
 'pilot':{'city_count':5,'candidate_first_city':'Bengaluru','candidate_following_cities':['Delhi','Mumbai','Hyderabad','Pune'],'city_selection_status':'confirmed_by_user','approved_cities':['Bengaluru','Delhi','Mumbai','Hyderabad','Pune']},
 'epochs':{'requested_years':[2010,2015,2020,2025,2026],'approved_years':[],'status':'requested_by_user_pending_coverage','interpretation':'2025 and 2026 are separate epochs','seasonal_windows':None,'latest_allowed_acquisition_date':'2026-11-22','latest_epoch_rule':'Only completed comparable seasonal windows; otherwise label provisional or unavailable'},
 'geospatial':{'comparison_grid_m':30,'boundary_source':None,'boundary_version':None,'aoi_files':[],'area_method':'approved equal-area CRS or geodesic pixel areas'},
 'classes':['built_up','cropland','woody_vegetation','other_vegetation','water','bare_ground'],
 'proposed_sources':{'historical':'Landsat Collection 2 Level-2 surface reflectance; Landsat 5 preferred for 2010 with Landsat 7 supplemental subject to gap masks; Landsat 8 and 9 for later years as available','recent_detail':'Sentinel-2 Level-2A','reference_labels':None},
 'proposed_quality_gates':{'overall_accuracy_min':0.85,'built_up_precision_min':0.85,'built_up_recall_min':0.85,'gain_precision_min':0.80,'gain_recall_min':0.80,'valid_coverage_min':0.90},
 'processing_provider':None,'budget':None,'named_owners':{},
 'phase_2_handoff':['confirm AOI geometry and source rights','inventory imagery coverage for each epoch','evaluate matched seasonal windows','identify independent reference data','benchmark processing and labeling cost']
}
def save(name,data): (root/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
save('study_config.json',config)
save('requirements.json',[dict(zip(['id','business_requirement','capability','requirement','acceptance'],r),priority='Must',status='Proposed') for r in requirements])
save('decisions.json',[dict(zip(['id','decision','owner_role','proposal','needed_by','status'],r)) for r in decisions])
save('milestones.json',[dict(zip(['id','relative_timing','outcome','status'],r)) for r in milestones])

d=start('Phase One Scope and Requirements','Establish a reviewable pilot scope for satellite-based urban expansion analysis. Phase 1 is in progress. This baseline defines the work and its acceptance conditions; the city sequence is confirmed and five epochs are requested. Seasonal coverage, boundaries and accountable owners remain open decisions. This Phase 1 revision supersedes the earlier three-epoch assumption in the BRD and PRD. Dataset acquisition begins in Phase 2 after the relevant study choices are resolved.')
h(d,'1 Objective','Enable planners to compare built-up extent and observable land cover across five requested epochs, inspect changes and export reproducible evidence. Validate the method for one city before expanding to five pilot cities. National production coverage follows a separate scaling decision.')
h(d,'2 Proposed study scope')
table(d,['Dimension','Proposed baseline'],[
 ('Geography','Confirmed city sequence: Bengaluru first, followed by Delhi, Mumbai, Hyderabad and Pune. AOI boundaries remain subject to selection.'),
 ('Observation periods','Requested: 2010, 2015, 2020, 2025 and 2026. Treat 2025 and 2026 separately; confirm seasonal coverage before finalizing epochs.'),
 ('Area boundaries','Freeze a city and peri-urban AOI per city. Boundary source, extent and version remain to be selected.'),
 ('Comparison grid','Common 30 m grid for historical metrics; recent higher-resolution detail kept separate.'),
 ('Cadence','Historical comparisons in the pilot. Use only completed seasonal windows for 2026 as of 22 November 2026; otherwise label it provisional or unavailable.')])
h(d,'3 Users and decisions','Planners inspect changes and prepare evidence reports. Analysts process imagery and investigate errors. Reviewers assess independent validation and release suitability. Administrators control access and processing limits. Nominate one accountable person for each role before Phase 1 signoff.')
h(d,'4 Scope exclusions','Exclude parcel ownership, legal enforcement, individual identification, causal attribution, future growth predictions and guaranteed live monitoring. Residential, commercial and industrial land use requires supporting records; the default output is observed land cover.')

page(d,'Functional requirements and user tasks')
p(d,'The following proposed Must requirements trace to the existing BRD. The structured requirements register contains the full acceptance statement for each item.')
table(d,['ID','Capability','Requirement'],[(r[0],r[2],r[3]) for r in requirements])
h(d,'Primary user acceptance scenario','A planner selects one approved city and two compatible epochs, inspects the map and quality indicators, identifies a built-up gain area, and exports an evidence package. The exported statistics match the displayed values and retain the observation windows, boundary version and release ID.')
h(d,'Secondary acceptance scenario','An analyst produces a candidate result. A reviewer checks independent accuracy, common valid coverage and interpretation limits before publication. A planner cannot access the draft. Failed quality checks trigger rework or a clearly documented exception.')

page(d,'Class definitions and acceptance measures')
table(d,['Class','Working definition and main ambiguity'],[
 ('Built-up','Constructed or impervious surfaces detectable at the analysis scale. Bare soil and mixed pixels require careful review.'),
 ('Cropland','Cultivated land supported by seasonal evidence. Fallow fields may resemble bare ground.'),
 ('Woody vegetation','Tree and shrub dominated cover under a consistently defined labeling rule; plantations require explicit guidance.'),
 ('Other vegetation','Non-woody vegetation outside identified cropland. Seasonal grass and crops may overlap spectrally.'),
 ('Water','Observable open water within the selected period. Seasonal variation and shadow require review.'),
 ('Bare ground','Exposed soil, rock or sand with little vegetation. Construction sites may be transitional.')])
p(d,'Finalize mixed-pixel rules and labeling examples before training. No-data and low-confidence flags are separate from classes. Additional classes such as snow or ice must be considered before expanding to regions where this taxonomy is inadequate.')
h(d,'Proposed measurable gates')
table(d,['Measure','Acceptance proposal'],[
 ('Independent classification','At least 85% overall accuracy and 85% built-up precision and recall for each city-epoch.'),
 ('Built-up gain detection','At least 80% precision and recall for each released comparison.'),
 ('Coverage','At least 90% valid area per epoch and pairwise common valid footprint for unqualified publication.'),
 ('Calculation consistency','Transition matrix sums to common valid area; gain minus loss equals net change.'),
 ('Provenance','All published outputs identify imagery, dates, masks, boundary, grid, model and code versions.'),
 ('User acceptance','At least four of five nominated planners complete core tasks without facilitation.')])
p(d,'These are proposed targets, not measured performance. Independent reference samples must be separate from training and model selection. Report class metrics, sample counts and uncertainty; each failed gate requires an explicit disposition.')

page(d,'Decisions schedule and phase exit')
table(d,['ID','Decision and status','Needed before'],[(r[0],r[1]+' — '+r[5],r[4]) for r in decisions])
h(d,'Phase One working schedule')
table(d,['Milestone','Relative timing','Outcome'],[(r[0],r[1],r[2]) for r in milestones])
p(d,'Day 1 is the working kickoff. This is an indicative five-working-day sequence, not a calendar commitment. The overall project estimate remains 12 weeks and must be revised after data feasibility and staffing are known.')
h(d,'Exit checklist')
bullets(d,['City sequence confirmed; finalize feasibility of the five requested benchmark years.','Agree AOI extent and the process for approving boundary sources and versions.','Accept observable classes, core requirements and initial quality gates.','Assign accountable scope, engineering and validation owners.','Record unresolved feasibility questions with owners and Phase 2 due points.','Record user or sponsor acceptance of the Phase 1 baseline.'])
page(d,'Phase Two readiness')
h(d,'Historical sensor feasibility','Prioritize Landsat 5 for 2010 and assess Landsat 7 as a supplement with explicit scan-line gap masks. Never count filled or missing observations as independent evidence. Check cross-sensor consistency before interpreting change. USGS documents Landsat 7 scan-line gaps: https://www.usgs.gov/landsat-missions/landsat-7')
h(d,'Phase Two handoff','Inventory imagery and boundaries for the selected city and years. Measure clear coverage across candidate seasonal windows, identify independent reference evidence, review dataset permissions, and estimate processing and labeling effort. City names are confirmed; draft geometry and requested epochs still need boundary approval and coverage validation. Benchmark the expanded scope of 25 city-epoch classifications rather than 15 before committing to the original timeline.')
h(d,'Acceptance record','Scope owner: __________________  Date: __________\nValidation owner: ______________  Date: __________\nBaseline decision: accepted / changes required')
d.save(root/'Phase_01_Scope_and_Requirements.docx')
assert len({r[0] for r in requirements})==len(requirements)
assert len({r[0] for r in decisions})==len(decisions)
for path in root.glob('*.json'):json.loads(path.read_text(encoding='utf-8'))
print('Created Phase 1 scope document and four validated JSON registers')
