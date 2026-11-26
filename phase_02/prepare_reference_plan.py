import json
from pathlib import Path
R=Path(__file__).resolve().parent
def save(name,obj):(R/name).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
sources=[
 {'name':'USGS Landsat Collection 2 Level-2','role':'Primary historical observations','years':[2010,2015,2020,2025,2026],'access':'USGS metadata anonymous; direct raster links require EarthExplorer login; public Planetary Computer mirror successfully probed','source':'https://www.usgs.gov/landsat-missions/landsat-data-access'},
 {'name':'Copernicus Sentinel-2 Level-2A','role':'Recent visual corroboration where date and availability match','years':'Check per acquisition; do not assume 2015 surface reflectance coverage','source':'https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2','limitation':'Not independent ground truth by itself; evidence dates and label interpretation must be recorded.'},
 {'name':'ESA WorldCover 2020 and 2021','role':'Candidate stratification and diagnostic comparison only','source':'https://esa-worldcover.org/en/data-access','limitation':'Predicted land-cover product; not automatic independent validation labels, and not a 2010 reference.'},
 {'name':'GHS-BUILT-S R2023A','role':'Context and broad built-up diagnostic comparison only','source':'https://human-settlement.emergency.copernicus.eu/ghs_buS2023.php','limitation':'Five-year values are interpolated or extrapolated; 2025 is not an independent observed validation target.'},
 {'name':'Dated independent imagery, field records or authoritative surveys','role':'Reference label evidence','access':'Must establish available evidence and usage rights per epoch','limitation':'No independent labels have been acquired yet. Historic 2010 evidence is a specific delivery dependency.'}
]
save('dataset_register.json',sources)
save('reference_label_plan.json',{
 'status':'protocol_prepared_reference_data_not_acquired','taxonomy':'phase_01/class_taxonomy.json','reference_unit':'Frozen 30m pixel footprint; label dominant cover with dated contextual evidence','target_epochs':[2010,2015,2020,2025,2026],
 'workflow':['Inventory date-specific reference evidence and record rights','Create spatially separated training, tuning and independent evaluation zones','Prepare exploratory labels without using evaluation samples for tuning','After candidate classification, define class and change strata','Draw stratified probability sample with known inclusion probabilities','Have interpreters label without viewing model predictions where practicable','Adjudicate disagreement and uncertain units; preserve all sampled units and reasons','Freeze reference version, evaluate confusion matrix with weights and intervals'],
 'sample_sizing':{'initial_floor_per_class_city_epoch':50,'six_class_planning_floor_per_city_epoch':300,'five_epoch_bengaluru_floor':1500,'five_city_five_epoch_floor':7500,'note':'Planning floors only; final sizes depend on class prevalence, confidence interval precision, clustering and rare-change needs. Samples for change assessment require separate allocation.'},
 'date_rules':'Prefer evidence in the January to March observation window; record offsets and reject unsupported temporal matches, especially 2025 versus 2026.',
 'required_fields':['sample_id','aoi_id','epoch','grid_row','grid_col','geometry','sampling_stratum','inclusion_probability','reference_class_code','evidence_source','evidence_acquisition_date','rights_reference','interpreter_id','label_date','confidence','mixed_cover_fraction','adjudicator_id','adjudication_status','dataset_split','reference_version'],
 'release_dependency':'Requester arranges independent reviewer before publication. Prepared protocol is not completed validation.'})
envelopes={'Delhi':[76.9,28.3,77.5,28.9],'Mumbai':[72.7,18.8,73.2,19.5],'Hyderabad':[78.1,17.1,78.8,17.8],'Pune':[73.55,18.25,74.15,18.85]}
features=[]
for name,(w,s,e,n) in envelopes.items():
 features.append({'type':'Feature','properties':{'city':name,'status':'candidate_not_frozen','official_boundary':False,'purpose':'Expansion study design; review extent before catalog inventory','aoi_version':'candidate-1'},'geometry':{'type':'Polygon','coordinates':[[[w,s],[e,s],[e,n],[w,n],[w,s]]]}})
(R/'expansion_candidate_aois.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},indent=2)+'\n')
save('phase_02_workplan.json',{'status':'in_progress','completed':['Dataset roles and source limitations documented','Independent label protocol and field schema prepared','Candidate expansion geometries prepared'],'remaining':['Complete all five QA pixel checks without acquisition errors','Check surface reflectance fill and atmospheric quality','Acquire dated reference evidence','Confirm remaining city extents and imagery coverage','Benchmark reflectance processing and revise delivery estimate'],'budget':'Public anonymous data access and local processing only; no paid service configured','timeline':'Do not commit the original 12 weeks until 7500-label planning floor, rare change review and processing benchmark are assessed'})
print('Prepared dataset register, reference labeling protocol, expansion candidates and workplan')
