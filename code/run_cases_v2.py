# -*- coding: utf-8 -*-
# Re-run every dispatch used by the manuscript with the reservoir storage
# bounds enforced, and write the results next to the previous set.
import gc
import json
import os
import sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dispatch_lp as d
DB = d.DB
OLD_PATH = os.path.join(d.BASE, "results", "case_results_v2.json")
OLD = json.load(open(OLD_PATH, encoding="utf-8")) if os.path.exists(OLD_PATH) else {}
_wv = pd.read_csv(os.path.join(DB, "wind_cf_validation.csv"))
_pv = json.load(open(os.path.join(DB, "pv_cf_validation.json"), encoding="utf-8"))
WF = {r.zone: r.raw_CF_70m / r.final_CF for r in _wv.itertuples()}
PF = {z: _pv["raw_cf"][z] / _pv["target_cf"][z] for z in _pv["target_cf"]}
WIND_ALT1 = {"西宁": 15 / 7.1727, "海北": 329 / 274.5618, "海东": 40 / 19.2198}
WIND_ALT2 = dict(WIND_ALT1, **{"黄化": 1305 / 1340, "玉树": 0.0})
RUNS = [
    ("Case 0 independent", "independent", dict(no_internal=True), {}),
    ("Case 1 copper plate", "copper", dict(copper=True), {}),
    ("Case 2 base", "base", {}, {}),
    ("Case 3 no reservoir regulation", "no_hydro", dict(hydro_fixed=True), {}),
    ("Case 4 double storage", "storage2", dict(storage_scale=2.0), {}),
    ("S transfer 40%", "base", dict(cap_scale=40 / 60), {}),
    ("S transfer 80%", "base", dict(cap_scale=80 / 60), {}),
    ("S transfer 100%", "base", dict(cap_scale=100 / 60), {}),
    ("S load 0.80", "base", {}, dict(_load=0.80)),
    ("S load 0.70", "base", {}, dict(_load=0.70)),
    ("S storage 0.5x", "base", dict(storage_scale=0.5), {}),
    ("S wind cap1", "base", {}, dict(wind_factor=WIND_ALT1)),
    ("S wind cap2", "base", {}, dict(wind_factor=WIND_ALT2)),
    ("Upper bound", "base", {}, dict(wind_factor=WF, pv_factor=PF)),
    ("Flat hydro budget", "base", dict(flat_hydro_budget=True), {}),
]
def show(name, s, o):
    print("%-32s acc %6.2f%% (%6.2f)  curtail %6.3f (%6.3f)  hydro %6.2f (%6.2f) "
          " imp %6.2f (%6.2f)  exp %6.2f (%6.2f)  cost %6.2f (%6.2f)" %
          (name, 100 * s["accommodation"], 100 * o.get("accommodation", float("nan")),
           s["curtail_TWh"], o.get("curtail_TWh", float("nan")),
           s["hydro_TWh"], o.get("hydro_TWh", float("nan")),
           s["import_TWh"], o.get("import_TWh", float("nan")),
           s["export_TWh"], o.get("export_TWh", float("nan")),
           s["cost_bn_CNY"], o.get("cost_bn_CNY", float("nan"))), flush=True)
if __name__ == "__main__":
    out = {}
    for name, case, kw, opt in RUNS:
        opts = dict(kw)
        load_scale = opt.get("_load", 0.6216)
        m = d.Model(8760, case, load_scale=load_scale, agg=2,
                    wind_factor=opt.get("wind_factor"),
                    pv_factor=opt.get("pv_factor"))
        r = m.solve(**opts)
        s = d.summarize(r, m)
        s["name"] = name
        out[name] = s
        show(name, s, OLD.get(name, {}))
        del m, r
        gc.collect()
    out_dir = os.path.join(d.BASE, "results")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "case_results_rerun.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", path, flush=True)
