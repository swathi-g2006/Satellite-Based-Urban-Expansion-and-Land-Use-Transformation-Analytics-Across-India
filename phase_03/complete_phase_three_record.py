"""Record technical preprocessing separately from scientific acceptance."""
import json
from pathlib import Path
R=Path(__file__).resolve().parent
p=R/'bengaluru_technical_acceptance.json'
if not p.exists():raise SystemExit('Run check_training_inputs.py first.')
summary=json.loads(p.read_text())
passed=all(x['technical_checks_pass'] for x in summary['epochs']) and all(x['coverage_gate_pass'] for x in summary['pairs'])
record={'phase':3,'status':'technical_preprocessing_complete_scientific_acceptance_pending' if passed else 'technical_preprocessing_failed','technical_inputs_complete':passed,'independent_scientific_acceptance':False,'epochs':summary['epochs'],'pairs':summary['pairs'],'reference':'phase_03/bengaluru_technical_acceptance.json','remaining':['Independent temporal and scientific source review before analytical release','Reference-based classification and change validation in Phases 2, 4 and 5']}
(R/'completion_record.json').write_text(json.dumps(record,indent=2)+'\n')
(R/'progress.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
