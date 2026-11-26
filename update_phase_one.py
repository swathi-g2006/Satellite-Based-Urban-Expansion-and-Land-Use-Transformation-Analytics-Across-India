from pathlib import Path
p=Path('build_phase_one.py')
s=p.read_text(encoding='utf-8')
replacements={
"'Before AOI acquisition','Open')":"'Before AOI acquisition','Confirmed by user')",
"'2016, 2020, 2025','Before imagery inventory','Open')":"'2010, 2015, 2020, 2025 and 2026 as separate epochs; 2026 subject to seasonal coverage','Before imagery inventory','Requested by user; coverage pending')",
"'city_selection_status':'awaiting_user_input','approved_cities':[]":"'city_selection_status':'confirmed_by_user','approved_cities':['Bengaluru','Delhi','Mumbai','Hyderabad','Pune']",
"'proposed_years':[2016,2020,2025],'approved_years':[],'status':'awaiting_user_input','seasonal_windows':None":"'requested_years':[2010,2015,2020,2025,2026],'approved_years':[],'status':'requested_by_user_pending_coverage','interpretation':'2025 and 2026 are separate epochs','seasonal_windows':None,'latest_allowed_acquisition_date':'2026-11-22','latest_epoch_rule':'Only completed comparable seasonal windows; otherwise label provisional or unavailable'",
"'historical':'Landsat Collection 2 Level-2 surface reflectance'":"'historical':'Landsat Collection 2 Level-2 surface reflectance; Landsat 5 preferred for 2010 with Landsat 7 supplemental subject to gap masks; Landsat 8 and 9 for later years as available'",
"city selection, dates, boundaries and accountable owners remain open decisions.":"the city sequence is confirmed and five epochs are requested. Seasonal coverage, boundaries and accountable owners remain open decisions. This Phase 1 revision supersedes the earlier three-epoch assumption in the BRD and PRD.",
"across three historical epochs":"across five requested epochs",
"Five cities; Bengaluru is the candidate first city. Delhi, Mumbai, Hyderabad and Pune are candidates for the next four. None is approved yet.":"Confirmed city sequence: Bengaluru first, followed by Delhi, Mumbai, Hyderabad and Pune. AOI boundaries remain subject to selection.",
"2016, 2020 and 2025, subject to user choice and data feasibility.":"Requested: 2010, 2015, 2020, 2025 and 2026. Treat 2025 and 2026 separately; confirm seasonal coverage before finalizing epochs.",
"('Cadence','Historical comparisons in the pilot; annual updates are a later operating decision.')":"('Cadence','Historical comparisons in the pilot. Use only completed seasonal windows for 2026 as of 22 November 2026; otherwise label it provisional or unavailable.')",
"'Confirm first pilot city, subsequent cities and benchmark years.'":"'City sequence confirmed; finalize feasibility of the five requested benchmark years.'",
"Do not treat candidate cities or draft geometry as approved inputs.":"City names are confirmed; draft geometry and requested epochs still need boundary approval and coverage validation. Benchmark the expanded scope of 25 city-epoch classifications rather than 15 before committing to the original timeline."
}
for old,new in replacements.items():
    assert old in s,old
    s=s.replace(old,new)
# Show decision status in the scope document, not only in the register.
s=s.replace("table(d,['ID','Decision','Needed before'],[(r[0],r[1],r[4]) for r in decisions])", "table(d,['ID','Decision and status','Needed before'],[(r[0],r[1]+' — '+r[5],r[4]) for r in decisions])")
needle="h(d,'3 Users and decisions'"
insert="p(d,'Source feasibility: prioritize Landsat 5 for 2010 and assess Landsat 7 as a supplement with explicit scan-line gap masks. Never count filled or missing observations as independent evidence. Check cross-sensor consistency before interpreting change. USGS documents Landsat 7 scan-line gaps: https://www.usgs.gov/landsat-missions/landsat-7')\n"
s=s.replace(needle,insert+needle)
p.write_text(s,encoding='utf-8')
exec(compile(s,str(p),'exec'))
