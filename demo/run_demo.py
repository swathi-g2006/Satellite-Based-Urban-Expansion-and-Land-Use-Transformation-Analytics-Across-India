"""Reproduce the provisional Bengaluru demonstration from staged imagery."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', required=True, help='Evidence snapshot date, YYYY-MM-DD')
    args = parser.parse_args()
    steps = [
        ('acquire_proxy_labels.py', []),
        ('train_and_predict.py', []),
        ('generate_changes.py', []),
        ('verify_demo.py', []),
        ('finish_demo.py', []),
        ('update_dashboard.py', ['--as-of', args.as_of]),
    ]
    for script, extra in steps:
        subprocess.run([sys.executable, str(ROOT/'demo'/script), *extra], cwd=ROOT, check=True)
    print('Provisional demonstration complete. Start: python phase_06/serve_dashboard.py --port 8766')

if __name__ == '__main__':
    main()
