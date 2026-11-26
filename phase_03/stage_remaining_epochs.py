import subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parent
for year in [2020,2025,2026]:
 subprocess.run([sys.executable,str(R/'stage_imagery.py'),'--year',str(year)],check=True,cwd=R.parent)
