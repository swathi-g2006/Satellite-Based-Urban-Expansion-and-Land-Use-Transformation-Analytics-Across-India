import sys,json,html,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent; W=R.parent
sys.path.insert(0,str(W/'.runtime/geospatial'))
import numpy as np
import rasterio
from PIL import Image,ImageDraw
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
data=read(R/'pixel_coverage_results.json')
assert data['aoi_sha256']==hashlib.sha256((W/'phase_01/bengaluru_study_aoi_v1.geojson').read_bytes()).hexdigest()
for entry in read(R/'qa_download_manifest.json'):
 with rasterio.open(W/entry['qa_pixel_file']) as qa, rasterio.open(W/entry['qa_radsat_file']) as sat:
  assert (qa.width,qa.height,qa.transform,qa.crs)==(sat.width,sat.height,sat.transform,sat.crs)
canvas=Image.new('RGB',(1500,720),'white');draw=ImageDraw.Draw(canvas)
draw.text((24,16),'Bengaluru January to March valid observation coverage',fill='black')
for i,e in enumerate(data['epochs']):
 with rasterio.open(R/'coverage'/f"valid_observation_count_{e['year']}.tif") as src:
  arr=src.read(1); inside=arr!=65535; valid=(arr>=3)&inside
  measured=100*valid.sum()/inside.sum()
  assert abs(measured-e['at_least_three_QA_valid_observations_pct'])<1e-9
  assert int(inside.sum())==e['aoi_grid_pixels']
  color=np.full((*arr.shape,3),245,dtype=np.uint8)
  color[inside & (arr==0)]=[180,35,35];color[inside & (arr==1)]=[235,125,45];color[inside & (arr==2)]=[235,200,55];color[valid]=[40,140,90]
  im=Image.fromarray(color);im.thumbnail((455,285))
  x=20+(i%3)*495;y=55+(i//3)*320
  canvas.paste(im,(x,y));draw.text((x,y+288),f"{e['year']}  |  at least 3 observations: {measured:.2f}%",fill='black')
draw.text((1010,440),'Red 0 observations | Orange 1 | Yellow 2',fill='black')
draw.text((1010,465),'Green at least 3 | Gray outside AOI',fill='black')
draw.text((1010,490),'QA coverage only; not model accuracy',fill='black')
canvas.save(R/'coverage'/'Bengaluru_QA_Coverage.png')
rows=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [e['year'],e['processed_scenes'],e['unique_acquisition_dates'],f"{e['at_least_three_QA_valid_observations_pct']:.2f}%",'Pass' if e['qa_coverage_gate_pass'] else 'Not passed',len(e['errors'])])+'</tr>' for e in data['epochs'])
pairs=''.join(f"<li>{p['first']} to {p['last']}: {p['common_three_observation_QA_valid_coverage_pct']:.2f}% common coverage</li>" for p in data['pairs'])
report='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Phase Two Data Feasibility Report</title><style>body{font:16px/1.55 system-ui;max-width:1050px;margin:42px auto;padding:0 24px;color:#17212b}h1{font-size:30px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #cbd5df;padding:10px;text-align:left}th{background:#edf2f5}img{width:100%}a{color:#075c9c}</style><h1>Phase Two Data Feasibility Report</h1><p>22 November 2026. Phase 2 is in progress. The Bengaluru catalog inventory, public QA raster access, first pixel-coverage assessment, dataset register and reference-label protocol are prepared. Independent labels and production reflectance feasibility remain outstanding.</p><h2>Measured Bengaluru QA coverage</h2><p>Frozen study envelope 77.3 to 77.9 degrees east and 12.7 to 13.3 degrees north. Results use the common 30 m grid and count unique valid acquisition dates after cloud, shadow, snow, fill and radiometric quality masks. Supplemental Landsat 7 gaps remain invalid. Percentages describe grid pixels, not geodesic area or classification accuracy.</p><table><tr><th>Year</th><th>Processed scenes</th><th>Dates</th><th>At least three observations</th><th>90 percent coverage gate</th><th>Access errors</th></tr>'''+rows+'''</table><img src="coverage/Bengaluru_QA_Coverage.png" alt="QA coverage by epoch"><h2>Pairwise valid footprint</h2><ul>'''+pairs+'''</ul><h2>Data access and benchmark</h2><p>USGS direct raster links redirected to EarthExplorer authentication. Anonymous Planetary Computer access returned valid TIFF bytes and supplied the cached QA files. One shared public container token avoids repeated signing requests. No paid cloud service or requester-pays request was used.</p><p>Successful QA files in the measured manifest total '''+f"{data['download_bytes']/1e6:.1f}"+''' MB. Timings in the metrics include local cache effects and are not a full reflectance processing benchmark. Six uint16 bands over the 4,806,307 AOI pixels require about 57.7 MB per epoch before compression, masks, source scenes and intermediate files; full disk and runtime needs must be measured.</p><h2>Reference data readiness</h2><p>The reference protocol specifies independent dated evidence, spatial separation from training, probability samples, inclusion weights, uncertainty and adjudication. The planning floor is 300 reference units per city-epoch, 1,500 for Bengaluru across five epochs and 7,500 across the full five-city scope. Rare-change assessment requires additional allocation. These are planning counts, not acquired labels.</p><p>WorldCover 2020 and 2021 can help stratify or diagnose results but must not become automatic independent truth. GHSL built-up values are interpolated or extrapolated across five-year epochs and cannot independently validate observed 2025 change. Historic 2010 evidence must be established separately.</p><h2>Remaining work before Phase Two completion</h2><ol><li>Resolve any failed QA downloads or coverage gates shown above.</li><li>Verify reflectance band read access, fill values, atmospheric quality and a representative processing benchmark.</li><li>Acquire dated independent reference evidence and confirm labeling effort.</li><li>Review candidate study envelopes for Delhi, Mumbai, Hyderabad and Pune, then inventory each city.</li><li>Revise staffing, schedule and cost estimates using the expanded 25 city-epoch scope.</li></ol><h2>Saved artifacts</h2><ul><li><a href="pixel_coverage_results.json">Measured coverage and method</a></li><li><a href="reference_label_plan.json">Reference labeling protocol</a></li><li><a href="dataset_register.json">Dataset register</a></li><li><a href="expansion_candidate_aois.geojson">Candidate expansion areas</a></li></ul><h2>Source documentation</h2><p><a href="https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands">USGS quality flags</a> · <a href="https://planetarycomputer.microsoft.com/docs/">Planetary Computer access</a> · <a href="https://esa-worldcover.org/en/data-access">ESA WorldCover</a> · <a href="https://human-settlement.emergency.copernicus.eu/ghs_buS2023.php">GHSL built-up product</a></p></html>'''
(R/'Phase_02_Data_Feasibility_Report.html').write_text(report,encoding='utf-8')
reflectance=read(R/'reflectance_access_probe.json')
assert len(reflectance)==30 and all(x.get('is_tiff') for x in reflectance)
report=report.replace('<h2>Reference data readiness</h2>','<p>Reflectance header access passed for all six analysis bands on one representative scene per epoch, 30 successful TIFF probes in total. Header access does not verify pixel values, atmospheric quality or processing runtime.</p><h2>Reference data readiness</h2>')
(R/'Phase_02_Data_Feasibility_Report.html').write_text(report,encoding='utf-8')
save(R/'progress.json',{'as_of':'2026-11-22','phase_2_status':'in_progress','completed':['Dataset inventory and candidate scene manifests','Public QA raster access established','QA coverage measured on frozen grid','Reference-label protocol and schema','Expansion candidate envelopes'],'remaining':['Reflectance validity and atmospheric checks','Reference evidence acquisition','Other city inventories and extent review','Full processing cost and runtime benchmark'],'qa_gate_all_epochs_pass':all(x['qa_coverage_gate_pass'] for x in data['epochs']),'coverage_checks_verified':True})
handoff=read(W/'phase_01/phase_02_handoff.json')
for x in handoff:
 if x['id']=='P2-01':x['status']='QA raster access verified; reflectance and full benchmark pending'
 if x['id']=='P2-02':x['status']='QA coverage measured; reflectance checks pending'
 if x['id']=='P2-03':x['status']='Protocol prepared; reference evidence acquisition pending'
 if x['id']=='P2-05':x['status']='Candidate AOIs prepared; review and benchmark pending'
save(W/'phase_01/phase_02_handoff.json',handoff)
print('Coverage artifacts verified and Phase 2 report created')
