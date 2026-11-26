import sys,json,copy
from pathlib import Path
sys.path.insert(0,'phase_08');import pilot_readiness as p
cfg=json.loads(Path('phase_08/pilot_registry.json').read_text());report=p.assess(cfg);assert len(report['cities'])==5 and not report['deployment_authorized'] and not report['paid_requests_made']
bad=copy.deepcopy(cfg);bad['cities'][0]['aoi_sha256']='0'*64;assert p.assess(bad)['cities'][0]['status']=='boundary_integrity_failed'
try:p.local('../outside-workspace');raise AssertionError('Path escape accepted')
except ValueError:pass
try:p.check_dashboard('https://example.com');raise AssertionError('External health request accepted')
except ValueError:pass
p.pilot_evidence=lambda:({'status':'ready_for_authorized_packaging','passed':1,'total':1},{})
r=p.assess(cfg);assert r['bengaluru_pilot_evidence_passed'] and all(not c['deployment_enabled'] for c in r['cities']);assert all(c['status']=='city_preparation_and_validation_required' for c in r['cities'][1:])
print('PASS: five-city inventory, changed boundary blocked, path escape and external health target rejected, pilot acceptance does not authorize expansion deployments.')
