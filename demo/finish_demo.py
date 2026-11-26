"""Document and package verified demonstration artifacts, never scientific releases."""
import hashlib
import html
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT/'demo'
def read(p):
    return json.loads(p.read_text(encoding='utf-8'))
def write(p, obj):
    p.write_text(json.dumps(obj, indent=2)+'\n', encoding='utf-8')

verified = read(HERE/'verification_report.json')
assert verified['status'] == 'working_provisional_demonstration_verified'
scope = {'status':'working_provisional_demonstration_complete', 'city':'Bengaluru',
         'authorization':'Working demonstration with clearly marked provisional results',
         'epochs':[2010,2015,2020,2025,2026], 'independent_validation':False,
         'scientific_release_approved':False, 'other_cities':'Unavailable; no predictions generated',
         'model':'One 2020 proxy-trained RandomForest transferred to five epochs',
         'reference_labels':'Machine-generated ESA WorldCover agreement; no independent ground truth'}
write(HERE/'scope.json',scope)
for phase in (4,5,6):
    p=ROOT/f'phase_{phase:02d}/progress.json'
    state=read(p)
    state['status']='provisional_demonstration_complete_scientific_acceptance_unestablished'
    state['demo']={'complete':True,'classified_epochs':5,'comparisons':5,
                   'model_count':1,'independent_validation':False,'scope':'demo/scope.json'}
    state['scientific_remaining']=state.pop('remaining',[])
    state['note']='Working demonstration completed using proxy labels. Independent scientific acceptance is not established.'
    if phase==4:
        state['ready_to_train']=False
        state['ready_to_train_scope']='Independent reference-based production training only'
        state['completed'].append('One proxy-trained demonstration model and five prediction rasters verified') if 'One proxy-trained demonstration model and five prediction rasters verified' not in state['completed'] else None
    if phase==5:
        state['provisional_change_results_generated']=True
        state['real_change_results_generated']=False
        state['real_change_results_scope']='Independently validated real-world changes'
        for e in state['classification_inputs']:
            e['provisional_classification_exists']=True
        state['completed'].append('Five actual model-predicted provisional change comparisons verified') if 'Five actual model-predicted provisional change comparisons verified' not in state['completed'] else None
    if phase==6:
        state['limitations']=[x for x in state['limitations'] if x!='No approved classification pairs or released city growth statistics']
        if 'Provisional predictions and exports are available; independent accuracy and true city growth are unestablished' not in state['limitations']:
            state['limitations'].append('Provisional predictions and exports are available; independent accuracy and true city growth are unestablished')
    write(p,state)

rows=''
for result in read(HERE/'change_results.json')['comparisons']:
    s=result['summary']
    rows+=f"<tr><td>{html.escape(result['pair'].replace('_',' to '))}</td><td>{s['built_up_gain_km2']:.2f}</td><td>{s['built_up_loss_km2']:.2f}</td><td>{s['built_up_net_change_km2']:.2f}</td><td>{s['pair_coverage_pct']:.2f}%</td></tr>"
report='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Bengaluru provisional demonstration</title>
<style>body{font:17px/1.6 system-ui;max-width:1000px;margin:40px auto;padding:0 24px;color:#173344}h1,h2{line-height:1.25}.notice{background:#fff0cd;border-left:6px solid #b67b17;padding:20px}table{border-collapse:collapse;width:100%}th,td{padding:10px;border-bottom:1px solid #ccd7dd;text-align:right}th:first-child,td:first-child{text-align:left}code{background:#eef3f5;padding:3px}a{color:#12617d}</style>
<h1>Bengaluru working demonstration</h1><p class="notice"><strong>PROVISIONAL RESULTS.</strong> This demonstration processes real imagery and model predictions. It does not establish independently validated land cover, urban growth or planning suitability.</p>
<p>Five six-class maps cover 2010, 2015, 2020, 2025 and 2026 on the frozen 30 m Bengaluru study envelope. This envelope is not a municipal boundary. Delhi, Mumbai, Hyderabad and Pune remain visibly unavailable.</p>
<h2>Open and reproduce</h2><p><a href="http://127.0.0.1:8766/#predictions">Open the local dashboard</a>. If the server is stopped, run <code>python phase_06/serve_dashboard.py --port 8766</code> from the project folder and keep that terminal open.</p>
<p>Rebuild from existing staged imagery with <code>python demo/run_demo.py --as-of 2026-11-26</code>. Downloading missing proxy-label data requires internet; cached model prediction and change steps use local inputs. The bundle contains results, not the multi-gigabyte raw imagery needed for a complete rerun.</p>
<h2>Training and evaluation</h2><p>One RandomForest with 100 trees was trained on 12,000 class-balanced 2020 proxy samples. Labels use agreement between the crosswalked ESA WorldCover 2020 and 2021 machine-generated maps. Six classes are built-up, cropland, woody vegetation, other vegetation, water and bare ground. The 9,000 held-out samples use separate spatial blocks with a one-block training buffer.</p>
<p><strong>Sample proxy agreement: 68.01%. Stratum-weighted proxy agreement: 62.99%.</strong> Built-up proxy precision is 71.16% and recall 78.47%. These compare against machine-generated labels; they are not independent ground-truth accuracy. The WorldCover crop service caps output at 2048 pixels; categorical crops were aligned to the frozen 30 m grid without adding spatial detail.</p>
<h2>Predicted built-up changes</h2><p>Areas below are uncorrected model-map differences over each pair's common valid footprint. They are not observed true change. Different pairs cover different valid footprints.</p>
<table><thead><tr><th>Years</th><th>Gain km²</th><th>Loss km²</th><th>Net km²</th><th>Common coverage</th></tr></thead><tbody>'''+rows+'''</tbody></table>
<p class="notice">Several predicted declines are implausible as urban trends. Sensor differences, temporal transfer, seasonal effects and classification errors can produce these patterns. Do not interpret these values as evidence that Bengaluru physically shrank. No independent change accuracy, error-adjusted areas or confidence intervals have been established.</p>
<h2>Imagery and technical checks</h2><p>Landsat Collection 2 surface reflectance supplies 2010, 2015 and 2020; independently processed Sentinel-2 Sen2Cor supplies 2025 and 2026. Valid model-input coverage is 99.95%, 99.76%, 90.85%, 99.70% and 99.54%, respectively. Cloud, aerosol and nodata policies, grid identity, checksums, class codes, spatial split separation, vote ranges, exact transition pixels and area balance passed automated checks. Every comparison exceeds the 90% common-coverage demo gate.</p>
<p>Local cross-sensor regression diagnostics were applied to 2025 and 2026 reflectances and indices recomputed. This is provisional normalization, not independently validated physical harmonization. Maximum class vote scores are uncalibrated; quality flags identify low scores and features outside the sampled training range.</p>
<h2>Files and attribution</h2><p>See <a href="models/training_and_proxy_evaluation.json">model evaluation</a>, <a href="verification_report.json">verification report</a>, <a href="change_results.json">change summaries</a> and <a href="provisional_demo_bundle.zip">result bundle</a>. Source-class TIFFs, vote scores and quality flags are in phase_04/demo_outputs; transition rasters, matrices and summaries are in phase_05/demo_outputs. The dashboard exports clearly tagged class TIFFs and provisional CSV tables.</p>
<p>Training source: ESA WorldCover project 2020/2021, CC-BY-4.0; contains modified Copernicus Sentinel data processed by the ESA WorldCover consortium. <a href="https://esa-worldcover.org/en/data-access">WorldCover data access</a>. Landsat imagery: USGS/NASA; Sentinel-2 imagery: Copernicus/ESA. Original source metadata and method limitations accompany the outputs.</p></html>'''
(HERE/'DEMO_REPORT.html').write_text(report,encoding='utf-8')
files=[HERE/'scope.json',HERE/'DEMO_REPORT.html',HERE/'verification_report.json',HERE/'change_results.json']
files+=list(HERE.glob('*.py'))+list((HERE/'models').glob('*'))+list((HERE/'approvals').glob('*.json'))
files+=[HERE/'proxy_labels/metadata.json']
files += [ROOT/'phase_05/change_analysis.py', ROOT/'phase_06/serve_dashboard.py', ROOT/'phase_06/build_dashboard.py', ROOT/'phase_01/class_taxonomy.json', ROOT/'phase_01/bengaluru_study_aoi_v1.geojson']
files += list((ROOT/'phase_06/dist').rglob('*'))
for phase in (4,5):
    files+=list((ROOT/f'phase_{phase:02d}/demo_outputs').glob('*/*'))
files=[p for p in files if p.is_file() and p.suffix in ('.py','.json','.csv','.tif','.html','.joblib','.js','.css','.png','.jpg')]
manifest={str(p.relative_to(ROOT)).replace('\\','/'):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}
write(HERE/'bundle_manifest.json',{'provisional':True,'scientific_release':False,'files':manifest})
archive=HERE/'provisional_demo_bundle.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for p in files+[HERE/'bundle_manifest.json']:
        z.write(p,str(p.relative_to(ROOT)))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name, rec in manifest.items():
        assert hashlib.sha256(z.read(name)).hexdigest()==rec['sha256']
print(json.dumps({'status':'provisional_demo_documented_and_packaged','files':len(files),'archive_bytes':archive.stat().st_size}))
