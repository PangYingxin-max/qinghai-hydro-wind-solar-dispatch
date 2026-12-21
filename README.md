# Qinghai hydro-wind-solar-storage dispatch: code and documentation

Repository: <https://github.com/PangYingxin-max/qinghai-hydro-wind-solar-dispatch>

Code and documentation for the manuscript:

> Network-aware multi-zone dispatch of hydro-wind-solar-storage systems with
> reconstructed and labelled wind-PV availability: a Qinghai case study

Target journal: *Renewable Energy*.

## Data-free repository

This repository deliberately contains only software and documentation. It
does not contain the raw WEATTECH dataset, derived data, model results or
figures. The regional hydro-wind-solar meteorological resource dataset is a
commercial custom non-public dataset provided by WEATTECH (Beijing) Technology
Co., Ltd. under a formal data-use authorization obtained on 13 September 2026.
The derived data used in the study are not publicly redistributed. Data
requests are subject to the data-use authorization and should be directed to
the corresponding author and the data provider. See
`docs/DATA_AVAILABILITY.md`.

## Contents

    code/        dispatch model, case runner and reconstruction scripts
    docs/        data availability, reproducibility and public-release notes
    README.md
    requirements.txt
    CITATION.cff
    LICENSE
    DATA_LICENSE.md

## Code overview

- `code/dispatch_lp.py`: zonal transport-constrained LP with reservoir and
  storage dynamics and the result summary.
- `code/reproduce_cases.py`: run one or all 15 cases and compare with the
  reference result file.
- `code/run_cases_v2.py`: batch runner that created the reference case file.
- `code/build_availability4.py`, `code/apply_wind_curve.py`,
  `code/build_pv_poa.py`, `code/validate_wind_cf.py`: reconstruction and
  validation scripts; these require the original provider workbooks.
- `code/crosscheck_hydro.py`: cross-check of the hydro ledger against the
  public hydropower asset dataset.
- `code/extract_figure_data.py`, `code/make_*.py`: figure-generation scripts
  used for the manuscript and supplement.

## Using the code

The code reads data from a directory named `data/` by default. Because this
repository is data-free, the dispatch can only be rerun by an authorized user
who has received the restricted data package. Set `QHSI_DATA_DIR` to its
location:

```bash
set QHSI_DATA_DIR=C:\path\to\restricted\data        # Windows
export QHSI_DATA_DIR=/path/to/restricted/data       # Linux or macOS
```

With the restricted data package available:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux or macOS
pip install -r requirements.txt
python code/reproduce_cases.py --case "Case 2 base"
python code/reproduce_cases.py --all
```

Without the restricted data package, the public repository is intended for
code inspection and audit; `reproduce_cases.py` will not run because `data/`
is intentionally absent. See `docs/REPRODUCIBILITY.md`.

## What is not included

- The raw WEATTECH demand, weather, hydro, storage and network workbooks.
- The derived data: reconstructed hourly availability, zonal demand, dispatch
  series, capacity ledgers, validation tables, model parameters and case
  results.
- The `results/` and `figures/` directories.
- Any records that would allow the provider's original workbooks to be
  reconstructed.

The public paired wind/PV competition data and the public hydropower asset
dataset are available from the sources cited in the manuscript.

## Provenance and limitations

The wind and PV resource fields are NASA POWER 15-minute reanalysis series.
The required NASA POWER acknowledgement is given in the manuscript. The raw
demand, weather, network and asset ledgers remain with the data provider.
The reconstruction scripts are included for audit; they require the original
workbooks.

The demand series is reconstructed from planning maxima and a system-wide
hourly load factor, not from metered demand. Curtailment is an estimate because
no curtailment meter is available. Reservoir inflow is monthly P50 held
constant within each day. The network is a transport model with derated
thermal ratings, not an AC power flow. Cost results are model-implied operating
costs under the stated weights and are not market prices. The results are
conditional on a single 2023 weather year.

## Citation and license

See `CITATION.cff`. The code is released under the MIT License (`LICENSE`).
No license is granted for the WEATTECH data or any derived data; see
`DATA_LICENSE.md`.
