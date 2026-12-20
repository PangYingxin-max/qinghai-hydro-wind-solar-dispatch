# Reproducibility

## Scope of the public repository

The public repository contains code and documentation only. It does not
contain the restricted data package, model results or figures. Full
reproduction requires the data package supplied to authorized users under the
WEATTECH data-use authorization. Without it, the repository is for code
inspection and audit.

## Environment

The code was tested with Python 3.12.4, NumPy 1.26.4, pandas 2.2.2, SciPy
1.13.1 and Matplotlib 3.8.4.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux or macOS
pip install -r requirements.txt
```

## Reproduce the cases with the restricted data package

Place the restricted data directory outside this repository, or under a path
that is not committed. Point the code at it:

```bash
set QHSI_DATA_DIR=C:\path\to\restricted\data        # Windows
export QHSI_DATA_DIR=/path/to/restricted/data       # Linux or macOS
```

From the repository root:

```bash
python code/reproduce_cases.py --case "Case 2 base"
python code/reproduce_cases.py --all
```

With the restricted data package present, the single-case command writes
`results/reproduced_Case_2_base.json` and compares every reported metric with
`data/case_results_v2.json`. The comparison should print `PASS`. The all-case
command writes `results/case_results_reproduced.json`.

The model uses two-hour steps (4,380 steps per year). The reconstruction and
validation tables are hourly.

## Reconstruction scripts

The scripts that rebuild the weather-to-power conversion require the original
provider workbooks and are included for audit and provenance. They are not
stand-alone entry points for the restricted derived-data package. The portable
entry points are `code/dispatch_lp.py` and `code/reproduce_cases.py`.
