# -*- coding: utf-8 -*-
"""Run the base case and the upper-bound case once and store the full
two-hourly dispatch series plus per-zone balances.  These series are the only
source used by the new result figures; no numbers are invented here."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dispatch_lp as d

DB = os.path.join(d.BASE, "outputs", "data_build")
ZONES = d.ZONES


def unanchored_factors():
    w = pd.read_csv(os.path.join(DB, "wind_cf_validation.csv"))
    wind = {r.zone: r.raw_CF_70m / r.final_CF for r in w.itertuples()}
    p = json.load(open(os.path.join(DB, "pv_cf_validation.json"), encoding="utf-8"))
    pv = {z: p["raw_cf"][z] / p["target_cf"][z] for z in p["target_cf"]}
    return wind, pv


def series(m, res, tag):
    x = res.x
    k = m.agg * 1e-6
    rows = {
        "step": np.arange(m.T),
        "hour": np.arange(m.T) * m.agg,
        "load": m.L.sum(axis=1) * k,
        "wind_avail": m.W.sum(axis=1) * k,
        "pv_avail": m.S.sum(axis=1) * k,
        "wind_used": x[m.w].sum(axis=1) * k,
        "pv_used": x[m.s].sum(axis=1) * k,
        "hydro_block": x[m.ho].sum(axis=1) * k,
        "hydro_res": x[m.hr].sum(axis=1) * k,
        "coal": x[m.g].sum(axis=1) * k,
        "import": x[m.imp].sum(axis=1) * k,
        "export": x[m.exp].sum(axis=1) * k,
        "sto_dis": x[m.dis].sum(axis=1) * k,
        "sto_ch": x[m.ch].sum(axis=1) * k,
        "shed": x[m.ls].sum(axis=1) * k,
    }
    for j, rr in enumerate(d.RES):
        rows["res_vol_%d" % j] = x[m.V][:, j].copy()
        rows["res_out_%d" % j] = x[m.hr][:, j] * k
        rows["res_turb_%d" % j] = x[m.q][:, j].copy()
        rows["res_spill_%d" % j] = x[m.sp][:, j].copy()
    for j, zi in enumerate(sorted(d.STORAGE, key=lambda q: d.ZI[q])):
        rows["soc_%s" % zi] = x[m.e][:, j].copy()
        rows["sto_dis_%s" % zi] = x[m.dis][:, j] * k
    df = pd.DataFrame(rows)
    df["curtail"] = df["wind_avail"] + df["pv_avail"] - df["wind_used"] - df["pv_used"]
    df["net_import"] = df["import"] - df["export"]
    p = os.path.join(DB, "dispatch_series_%s.csv" % tag)
    df.to_csv(p, index=False)
    print("wrote", p, flush=True)

    zrows = []
    res_zone = [d.ZI[rr["zone"]] for rr in d.RES]
    for i, z in enumerate(ZONES):
        wa, pa = m.W[:, i].sum() * k, m.S[:, i].sum() * k
        wu, pu = x[m.w][:, i].sum() * k, x[m.s][:, i].sum() * k
        hydro = x[m.ho][:, i].sum() * k
        for kk, zi in enumerate(res_zone):
            if zi == i:
                hydro += x[m.hr][:, kk].sum() * k
        zrows.append(dict(
            zone=z,
            wind_avail_TWh=wa, pv_avail_TWh=pa, wind_used_TWh=wu, pv_used_TWh=pu,
            curtail_TWh=wa + pa - wu - pu,
            accommodation=(wu + pu) / (wa + pa),
            hydro_TWh=float(hydro),
            load_TWh=float(m.L[:, i].sum() * k),
            shed_TWh=float(x[m.ls][:, i].sum() * k),
        ))
    zdf = pd.DataFrame(zrows)
    p = os.path.join(DB, "dispatch_zone_%s.csv" % tag)
    zdf.to_csv(p, index=False, encoding="utf-8-sig")
    print(zdf.to_string(), flush=True)
    print("wrote", p, flush=True)


def zone_monthly():
    """Zone-level monthly wind, PV and demand energy used by every case."""
    load = pd.read_csv(os.path.join(DB, "load_zone_hourly_2023.csv"))
    vre = pd.read_csv(os.path.join(DB, "renewable_zone_available_MW_2023.csv"))
    month = pd.to_datetime(load["timestamp"]).dt.month
    out = []
    for z in ZONES:
        for mth in range(1, 13):
            sel = (month == mth).to_numpy()
            out.append(dict(
                zone=z, month=mth,
                wind_TWh=float(vre["wind_avail_MW_" + z].to_numpy()[sel].sum() * 1e-6),
                pv_TWh=float(vre["pv_avail_MW_" + z].to_numpy()[sel].sum() * 1e-6),
                load_TWh=float(load["load_" + z + "_MW"].to_numpy()[sel].sum() * 1e-6),
            ))
    df = pd.DataFrame(out)
    p = os.path.join(DB, "zone_monthly_energy.csv")
    df.to_csv(p, index=False, encoding="utf-8-sig")
    print("wrote", p, flush=True)


if __name__ == "__main__":
    zone_monthly()
    wf, pf = unanchored_factors()
    m = d.Model(8760, "base", agg=2, load_scale=0.6216)
    r = m.solve()
    print("base success", r.success, flush=True)
    series(m, r, "base")
    del m, r

    m = d.Model(8760, "base", agg=2, load_scale=0.6216, wind_factor=wf, pv_factor=pf)
    r = m.solve()
    print("upper success", r.success, flush=True)
    series(m, r, "upper")
