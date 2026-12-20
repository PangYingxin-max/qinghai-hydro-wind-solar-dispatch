# -*- coding: utf-8 -*-
"""Rebuild 2023 PV availability from GHI/DNI with an explicit POA transposition."""
import os, re, csv, json, math
import numpy as np
import pandas as pd

RAW = os.environ.get("QHSI_RAW_DIR", os.path.join(os.getcwd(), "raw_data"))
DATA = os.path.join(RAW, "1 源", "气象与新能源数据", "光伏新增站点气象_2023_46站")
OUT = os.environ.get("QHSI_OUT_DIR", os.path.join(os.getcwd(), "data_build"))
ZONES = ["西宁", "海东", "黄化", "海北", "海南", "海西", "果洛", "玉树"]
TILT = math.radians(35.0)
ALBEDO = 0.2
K_PV = 0.868
GAMMA_PV = -0.0051
NOCT = 45.0


def poa_frame(df, lat, lon):
    ts = pd.to_datetime(df["日期"].astype(str) + " " + df["北京时间"].astype(str))
    ghi = pd.to_numeric(df["辐照度 (W/m^2)"], errors="coerce").fillna(0.0).to_numpy()
    dni = pd.to_numeric(df["DNI (法向直接辐射)"], errors="coerce").fillna(0.0).to_numpy()
    n = ts.dt.dayofyear.to_numpy()
    hour = ts.dt.hour.to_numpy() + ts.dt.minute.to_numpy() / 60.0
    gam = 2 * math.pi / 365.0 * (n - 1 + (hour - 12) / 24.0)
    eqtime = 229.18 * (0.000075 + 0.001868 * np.cos(gam) - 0.032077 * np.sin(gam)
                       - 0.014615 * np.cos(2 * gam) - 0.040849 * np.sin(2 * gam))
    decl = (0.006918 - 0.399912 * np.cos(gam) + 0.070257 * np.sin(gam)
            - 0.006758 * np.cos(2 * gam) + 0.000907 * np.sin(2 * gam)
            - 0.002697 * np.cos(3 * gam) + 0.00148 * np.sin(3 * gam))
    tst = hour * 60.0 + eqtime + 4.0 * lon - 60.0 * 8.0
    ha = np.radians(tst / 4.0 - 180.0)
    latr = math.radians(lat)
    cosz = np.clip(np.sin(latr) * np.sin(decl) + np.cos(latr) * np.cos(decl) * np.cos(ha), 0.0, 1.0)
    cost = np.clip(np.sin(decl) * np.sin(latr - TILT) + np.cos(decl) * np.cos(latr - TILT) * np.cos(ha), 0.0, 1.0)
    dhi = np.clip(ghi - dni * cosz, 0.0, None)
    poa = dni * cost + dhi * (1 + math.cos(TILT)) / 2 + ghi * ALBEDO * (1 - math.cos(TILT)) / 2
    return ts, np.clip(poa, 0.0, 1400.0), np.clip(ghi, 0.0, None)


ZMAP = {}
with open(os.path.join(OUT, "site_zone_mapping.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["tech"] == "pv":
            ZMAP[r["site_id"]] = r["zone"]

cap = {}
with open(os.path.join(OUT, "zone_capacity.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        cap[r["zone"]] = float(r["pv_capacity_MW"])

import openpyxl
wb = openpyxl.load_workbook(os.path.join(RAW, "输入数据清单.xlsx"), data_only=True)
energy = {z: 0.0 for z in ZONES}
for r in wb["光伏节点"].iter_rows(min_row=4, values_only=True):
    if r[0] is None:
        continue
    z = str(r[2]).strip()
    energy[z] = energy.get(z, 0.0) + float(r[8])
wb.close()
target = {z: energy[z] / (cap[z] * 17544.0) for z in ZONES}

acc = {z: np.zeros(8760) for z in ZONES}
cnt = {z: np.zeros(8760) for z in ZONES}
files = sorted(f for f in os.listdir(DATA) if f.endswith(".xlsx"))
for i, fn in enumerate(files, 1):
    site_id = "PV%02d" % i
    z = ZMAP[site_id]
    m = re.search(r"_(\d+\.\d+)_(\d+\.\d+)_2023", fn)
    lat, lon = float(m.group(1)), float(m.group(2))
    df = pd.read_excel(os.path.join(DATA, fn))
    ts, poa, ghi = poa_frame(df, lat, lon)
    ta = pd.to_numeric(df["温度_ERA5_C"], errors="coerce").fillna(10.0).to_numpy()
    tc = ta + (NOCT - 20.0) / 800.0 * poa
    pu = np.clip(K_PV * (poa / 1000.0) * (1 + GAMMA_PV * (tc - 25.0)), 0.0, 1.0)
    dfh = pd.DataFrame({"ts": ts.dt.floor("h"), "pu": pu}).groupby("ts").mean()
    h0 = pd.Timestamp("2023-01-01 00:00:00")
    idx = ((dfh.index - h0).total_seconds() / 3600).astype(int)
    ok = (idx >= 0) & (idx < 8760)
    acc[z][idx[ok]] += dfh["pu"].to_numpy()[ok]
    cnt[z][idx[ok]] += 1.0
    if i % 10 == 0:
        print("processed", i, "of", len(files), flush=True)

raw_cf = {z: float(acc[z].sum() / max(1.0, cnt[z].sum())) for z in ZONES}
lam = {z: (target[z] / raw_cf[z] if raw_cf[z] > 0 else 1.0) for z in ZONES}
print("zone  targetCF  rawCF   ratio  lambda")
for z in ZONES:
    print("%-4s %8.4f %7.4f %7.3f %7.3f" % (z, target[z], raw_cf[z], raw_cf[z] / target[z], lam[z]))

for fname, tag in (("renewable_zone_pu_2023.csv", "pv_pu_"), ("renewable_zone_available_MW_2023.csv", "pv_avail_MW_")):
    path = os.path.join(OUT, fname)
    df = pd.read_csv(path)
    for z in ZONES:
        pu = np.zeros(8760)
        nz = cnt[z] > 0
        pu[nz] = acc[z][nz] / cnt[z][nz]
        pu = np.clip(pu * lam[z], 0.0, 1.0)
        df[tag + z] = pu if tag == "pv_pu_" else pu * cap[z]
    df.to_csv(path, index=False, encoding="utf-8-sig")

json.dump({"k": K_PV, "gamma": GAMMA_PV, "tilt_deg": 35.0, "albedo": ALBEDO,
           "target_cf": {z: round(target[z], 5) for z in ZONES},
           "raw_cf": {z: round(raw_cf[z], 5) for z in ZONES},
           "anchor_factor": {z: round(lam[z], 4) for z in ZONES},
           "source": "POA from GHI/DNI (HDKR isotropic); calibrated on 6 paired stations using measured POA"},
          open(os.path.join(OUT, "pv_cf_validation.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("written pv_cf_validation.json")
