import json
from pathlib import Path
R=Path(__file__).resolve().parent
inventory=json.loads((R/'expansion_inventory.json').read_text())
assert len(inventory['results'])==20 and all(x['status']=='complete' for x in inventory['results'])
progress=json.loads((R/'progress.json').read_text())
progress['completed']+=['Frozen expansion study envelopes for all four additional cities','All 20 additional city-year catalog inventories','Public 2015 expert reference dataset metadata and source assessment']
progress['remaining']=['Reflectance fill and atmospheric feasibility checks','Acquire and assess dated independent reference evidence by city and epoch','Measure other-city pixel coverage','Full processing runtime and storage benchmark']
progress['phase_2_status']='in_progress_not_complete'
(R/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
rows=''.join('<tr><td>'+r['city']+'</td><td>'+str(r['year'])+'</td><td>'+str(r['preferred_season_records'])+'</td></tr>' for r in inventory['results'])
p=R/'Phase_02_Data_Feasibility_Report.html';s=p.read_text()
section='<h2>Expanded inventory update</h2><p>All 20 additional city-year catalog queries completed. These are intersecting Tier 1 candidate records from preferred sensors in January to March, not measured clear-pixel coverage.</p><table><tr><th>City</th><th>Year</th><th>Candidate scenes</th></tr>'+rows+'</table><h2>Reference readiness assessment</h2><p>Public expert-interpreted 2015 reference data identified at <a href="https://zenodo.org/records/14871660">Geo-Wiki 2015</a>. The source file is about 1.97 GB; local city counts and suitability are not verified. NRSC Bhuvan provides historical context, but epoch offsets and scale prevent treating those maps as exact-date independent labels. See <a href="reference_source_assessment.json">reference source assessment</a>.</p><p><strong>Phase 2 remains incomplete.</strong> Reflectance and atmospheric checks, independent reference acquisition, other-city pixel coverage and the full processing benchmark remain required.</p>'
s=s.replace('</html>',section+'</html>');p.write_text(s,encoding='utf-8')
print('Verified 20 expansion inventories and recorded remaining Phase 2 gates')
