"""Resume all selected seasonal bands, then build only complete epoch manifests."""
import json,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parent
W=R.parent
for year in [2010,2015,2020,2025,2026]:
 result=subprocess.run([sys.executable,str(R/'stage_imagery.py'),'--year',str(year)],cwd=W)
 if result.returncode: raise SystemExit(result.returncode)
 selected=json.loads((W/'phase_02/qa_download_manifest.json').read_text())
 expected=sum(e['year']==year for e in selected)
 manifest=R/f'manifest_{year}.json'
 actual=len(json.loads(manifest.read_text())['scenes']) if manifest.exists() else 0
 if actual!=expected:
  print(f'INCOMPLETE {year}: {actual}/{expected} scenes; refusing partial seasonal composite',flush=True)
  continue
 subprocess.run([sys.executable,str(R/'preprocess.py'),'--manifest',str(manifest),'--output',str(R/'outputs'/str(year))],cwd=W,check=True)
subprocess.run([sys.executable,str(W/'phase_04/prepare_classification.py')],cwd=W,check=True)
