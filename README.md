# Satellite-Based Urban Expansion and Land-Use Transformation Analytics Across India

Python workflows for satellite imagery feasibility screening, preprocessing, land-cover classification, urban change analysis, dashboard delivery, release checks, and multi-city pilot preparation.

## Project layout

- `phase_01`: study scope, requirements, taxonomy, and Bengaluru study boundary.
- `phase_02`: imagery inventory, coverage checks, and reference-data planning.
- `phase_03`: imagery acquisition, verified transfer, preprocessing, and sensor checks.
- `phase_04`: land-cover classification.
- `phase_05`: change analysis.
- `phase_06`: dashboard builder and packaged web interface.
- `phase_07`: release readiness and archive verification.
- `phase_08`: city configurations and pilot rollout checks.
- `demo`: provisional Bengaluru demonstration workflows.
- `qa`: verification scripts.
- `deliverables`: project documents and visual-generation scripts.

## View the dashboard

With Python 3.12 installed, run from the repository root:

```sh
python phase_06/serve_dashboard.py --port 8767
```

Open http://127.0.0.1:8767. Dashboard image layers depend on locally generated assets; excluded raster inputs and outputs must be acquired or regenerated for the complete analysis.

## Analysis environment

```sh
python -m venv .venv
python -m pip install -r requirements.txt
```

Activate the virtual environment before running analysis scripts. Review each phase's HTML guide and JSON configuration before acquisition or processing. Some scripts contain Windows-specific transfer handling. The existing scripts also look for optional local packages under `.runtime/geospatial`; that directory is excluded from Git.

The demonstration is provisional and does not establish independently validated classification accuracy. Release readiness is governed by the checks in `phase_07`.

Satellite rasters, downloaded blocks, trained model binaries, runtime dependencies, and ZIP bundles are excluded from this source repository. Existing JSON reports describe local execution snapshots and may refer to those excluded artifacts.
