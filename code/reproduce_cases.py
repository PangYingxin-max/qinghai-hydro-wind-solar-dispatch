# -*- coding: utf-8 -*-
"""Reproduce the 15 SI runs from the packaged derived data.

Examples:
  python code/reproduce_cases.py --case "Case 2 base"
  python code/reproduce_cases.py --all --out results/case_results_reproduced.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import dispatch_lp as d  # noqa: E402

DATA = Path(os.environ.get("QHSI_DATA_DIR", ROOT / "data"))
REFERENCE = DATA / "case_results_v2.json"

_wv = pd.read_csv(DATA / "wind_cf_validation.csv")
_pv = json.loads((DATA / "pv_cf_validation.json").read_text(encoding="utf-8"))
WF = {r.zone: r.raw_CF_70m / r.final_CF for r in _wv.itertuples()}
PF = {z: _pv["raw_cf"][z] / _pv["target_cf"][z] for z in _pv["target_cf"]}
WIND_ALT1 = {"西宁": 15 / 7.1727, "海北": 329 / 274.5618, "海东": 40 / 19.2198}
WIND_ALT2 = dict(WIND_ALT1, **{"黄化": 1305 / 1340, "玉树": 0.0})

RUNS = {
    "Case 0 independent": ("independent", {"no_internal": True}, {}),
    "Case 1 copper plate": ("copper", {"copper": True}, {}),
    "Case 2 base": ("base", {}, {}),
    "Case 3 no reservoir regulation": ("no_hydro", {"hydro_fixed": True}, {}),
    "Case 4 double storage": ("storage2", {"storage_scale": 2.0}, {}),
    "S transfer 40%": ("base", {"cap_scale": 40 / 60}, {}),
    "S transfer 80%": ("base", {"cap_scale": 80 / 60}, {}),
    "S transfer 100%": ("base", {"cap_scale": 100 / 60}, {}),
    "S load 0.80": ("base", {}, {"_load": 0.80}),
    "S load 0.70": ("base", {}, {"_load": 0.70}),
    "S storage 0.5x": ("base", {"storage_scale": 0.5}, {}),
    "S wind cap1": ("base", {}, {"wind_factor": WIND_ALT1}),
    "S wind cap2": ("base", {}, {"wind_factor": WIND_ALT2}),
    "Upper bound": ("base", {}, {"wind_factor": WF, "pv_factor": PF}),
    "Flat hydro budget": ("base", {"flat_hydro_budget": True}, {}),
}

METRICS = [
    "cost_bn_CNY", "load_TWh", "shed_TWh", "curtail_TWh", "re_avail_TWh",
    "re_used_TWh", "wind_used_TWh", "pv_used_TWh", "hydro_TWh", "coal_TWh",
    "import_TWh", "export_TWh", "storage_through_TWh", "accommodation",
]


def run_one(name):
    case, kw, opt = RUNS[name]
    model = d.Model(
        8760,
        case,
        load_scale=opt.get("_load", 0.6216),
        agg=2,
        wind_factor=opt.get("wind_factor"),
        pv_factor=opt.get("pv_factor"),
    )
    res = model.solve(**dict(kw))
    out = d.summarize(res, model)
    out["name"] = name
    if not out.get("success", False):
        raise RuntimeError(out.get("message", "LP failed"))
    return out


def compare(result, reference, tolerance=1e-4):
    worst = (0.0, "", "", 0.0, 0.0)
    for name, got in result.items():
        if name not in reference:
            continue
        ref = reference[name]
        for key in METRICS:
            scale = max(1.0, abs(float(ref[key])))
            dev = abs(float(got[key]) - float(ref[key])) / scale
            if dev > worst[0]:
                worst = (dev, name, key, float(got[key]), float(ref[key]))
    return worst, worst[0] < tolerance


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="Case 2 base", choices=list(RUNS))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default="")
    ap.add_argument("--no-compare", action="store_true")
    args = ap.parse_args()

    names = list(RUNS) if args.all else [args.case]
    result = {}
    for name in names:
        print(f"running {name} ...", flush=True)
        result[name] = run_one(name)

    if args.out:
        out_path = Path(args.out)
    elif args.all:
        out_path = ROOT / "results" / "case_results_reproduced.json"
    else:
        safe = args.case.replace(" ", "_").replace("/", "_")
        out_path = ROOT / "results" / f"reproduced_{safe}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {out_path}")

    if not args.no_compare and REFERENCE.exists():
        reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
        worst, ok = compare(result, reference)
        print(
            "max normalized deviation: %.3e (%s / %s; reproduced %.9g, reference %.9g)"
            % (worst[0], worst[1], worst[2], worst[3], worst[4])
        )
        print("comparison:", "PASS" if ok else "FAIL")
        if not ok:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
