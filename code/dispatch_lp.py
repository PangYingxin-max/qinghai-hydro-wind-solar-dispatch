# -*- coding: utf-8 -*-
"""Zonal transport-constrained hydro-wind-solar-storage dispatch (LP).

The model is deliberately transparent: one node per administrative zone, one
aggregate dispatchable thermal block, three explicit reservoirs, an
energy-limited block for the remaining hydro, and four storage zones.  Network
corridors are transport constraints whose base ratings are 60% of the summed
35 C thermal ratings of the underlying 750 kV circuits (40-100% is tested in
the sensitivity analysis).
"""
import os, json, argparse
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.optimize import linprog

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Portable layout for the supplementary package: data live in ../data.  The
# environment variable lets a reviewer point the same code at another copy.
DB = os.environ.get("QHSI_DATA_DIR", os.path.join(BASE, "data"))
ZONES = ["西宁", "海东", "黄化", "海北", "海南", "海西", "果洛", "玉树"]
ZI = {z: i for i, z in enumerate(ZONES)}

# reservoir: name, zone, capacity MW, annual energy TWh, Vmin, Vmax, initial frac,
# monthly P50 inflow Jan..Dec (m3/s)
RES = [
    dict(name="Longyangxia", zone="海西", cap=1280.0, twh=5.8905,
         vmin=5350.0, vmax=24700.0, v0=0.55,
         q=[174, 169, 254, 490, 690, 858, 1200, 1290, 1050, 823, 492, 220]),
    dict(name="Laxiwa", zone="西宁", cap=4200.0, twh=10.1515,
         vmin=856.0, vmax=1006.0, v0=0.55,
         q=[174, 169, 254, 490, 690, 858, 1200, 1290, 1050, 823, 492, 220]),
    dict(name="Lijiaxia", zone="西宁", cap=2000.0, twh=5.7652,
         vmin=1590.0, vmax=1648.0, v0=0.55,
         q=[185, 180, 264, 500, 695, 859, 1200, 1320, 1070, 839, 506, 235]),
]

OTHER_HYDRO_CAP = {"西宁": 295.0, "海东": 3298.1, "黄化": 527.75, "海北": 0.0,
                   "海南": 510.0, "海西": 215.5, "果洛": 48.0, "玉树": 22.5}
OTHER_HYDRO_TWH = 17.90
MONTH_W = np.array([174, 169, 254, 490, 690, 858, 1200, 1290, 1050, 823, 492, 220], dtype=float)
MONTH_W = MONTH_W * np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
MONTH_W = MONTH_W / MONTH_W.sum()

# internal corridors (z1, z2, MW at 60% of 35 C rating)
ARCS = [
    ("西宁", "海西", 8358.0), ("西宁", "海东", 3095.0), ("西宁", "海南", 11453.0),
    ("西宁", "海北", 1200.0), ("海东", "黄化", 1500.0), ("西宁", "黄化", 800.0),
    ("海南", "果洛", 10370.0), ("果洛", "玉树", 6191.0), ("海西", "果洛", 6191.0),
    ("海南", "黄化", 600.0), ("海西", "海北", 500.0),
]

# external interfaces: zone, import/export cap MW
# Outward/inward transfer capability: 8 GW in total, representing the
# Qinghai-Henan UHVDC (8 GW) plus derated 750 kV AC ties.  It is split
# between the two load-centre gateways.
EXT = [("西宁", 4000.0), ("海东", 4000.0)]

STORAGE = {"海西": (1167.0, 4668.0), "海南": (375.0, 1500.0),
           "玉树": (75.0, 300.0), "海北": (150.0, 300.0)}

COST_COAL, COST_IMPORT, REV_EXPORT = 350.0, 450.0, 50.0
PEN_CURT, PEN_SHED, COST_STOR, COST_HYDRO = 300.0, 5000.0, 2.0, 80.0
COAL_ZONE = "海东"  # the 600 MW thermal block sits at the eastern load centre


def load_inputs(hours=8760, start=0, agg=1):
    load = pd.read_csv(os.path.join(DB, "load_zone_hourly_2023.csv"))
    vre = pd.read_csv(os.path.join(DB, "renewable_zone_available_MW_2023.csv"))
    L = load[["load_" + z + "_MW" for z in ZONES]].to_numpy()[start:start + hours]
    W = vre[["wind_avail_MW_" + z for z in ZONES]].to_numpy()[start:start + hours]
    S = vre[["pv_avail_MW_" + z for z in ZONES]].to_numpy()[start:start + hours]
    if agg > 1:
        n = (hours // agg) * agg
        L = L[:n].reshape(-1, agg, L.shape[1]).mean(axis=1)
        W = W[:n].reshape(-1, agg, W.shape[1]).mean(axis=1)
        S = S[:n].reshape(-1, agg, S.shape[1]).mean(axis=1)
    return L, W, S


def inflow_series(qmonth, hours, start=0, agg=1):
    # 2023 calendar; constant within each day
    days = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    q = np.zeros(8760)
    h0 = 0
    for m in range(12):
        n = days[m] * 24
        q[h0:h0 + n] = qmonth[m]
        h0 += n
    q = q[start:start + hours]
    if agg > 1:
        n = (len(q) // agg) * agg
        q = q[:n].reshape(-1, agg).mean(axis=1)
    return q


class Model:
    def __init__(self, hours=8760, case="base", load_scale=1.0, start=0, agg=1, wind_factor=None,
                 pv_factor=None):
        self.agg = agg
        self.T = hours // agg
        self.case = case
        self.L, self.W, self.S = load_inputs(hours, start, agg)
        self.L = self.L * load_scale
        if wind_factor:
            for z, f in wind_factor.items():
                self.W[:, ZI[z]] *= f
        if pv_factor:
            for z, f in pv_factor.items():
                self.S[:, ZI[z]] *= f
        self.start = start
        self.blocks = []
        self.n = 0
        self._layout()

    def _block(self, name, *shape):
        size = int(np.prod(shape))
        self.blocks.append((name, self.n, size, shape))
        index = np.arange(self.n, self.n + size).reshape(shape)
        self.n += size
        return index

    def _layout(self):
        T, Z = self.T, len(ZONES)
        self.g = self._block("g", T, 1)
        self.hr = self._block("hr", T, len(RES))
        self.q = self._block("q", T, len(RES))
        self.sp = self._block("sp", T, len(RES))
        self.V = self._block("V", T, len(RES))
        self.ho = self._block("ho", T, Z)
        self.w = self._block("w", T, Z)
        self.s = self._block("s", T, Z)
        self.ls = self._block("ls", T, Z)
        self.ch = self._block("ch", T, len(STORAGE))
        self.dis = self._block("dis", T, len(STORAGE))
        self.e = self._block("e", T, len(STORAGE))
        self.imp = self._block("imp", T, len(EXT))
        self.exp = self._block("exp", T, len(EXT))
        self.f = self._block("f", T, len(ARCS))

    def solve(self, cap_scale=1.0, storage_scale=1.0, hydro_fixed=False,
              copper=False, no_internal=False, flat_hydro_budget=False):
        T, Z, R, A, E, NS = self.T, len(ZONES), len(RES), len(ARCS), len(EXT), len(STORAGE)
        rows, cols, vals, rhs = [], [], [], []
        r = 0

        def add(coefs, b):
            nonlocal r
            for c, v in coefs:
                rows.append(r); cols.append(c); vals.append(v)
            rhs.append(b); r += 1

        # ---- equality: zone balance
        for t in range(T):
            for z in range(Z):
                co = [(self.ho[t, z], 1.0),
                      (self.w[t, z], 1.0), (self.s[t, z], 1.0),
                      (self.ls[t, z], 1.0)]
                if ZI[COAL_ZONE] == z:
                    co.append((self.g[t, 0], 1.0))
                for k, rr in enumerate(RES):
                    if ZI[rr["zone"]] == z:
                        co.append((self.hr[t, k], 1.0))
                for k, zi in enumerate(sorted(STORAGE, key=lambda x: ZI[x])):
                    if ZI[zi] == z:
                        co.append((self.dis[t, k], 1.0)); co.append((self.ch[t, k], -1.0))
                for k, (z1, z2, _) in enumerate(ARCS):
                    if ZI[z1] == z:
                        co.append((self.f[t, k], -1.0))
                    if ZI[z2] == z:
                        co.append((self.f[t, k], 1.0))
                for k, (zi, _) in enumerate(EXT):
                    if ZI[zi] == z:
                        co.append((self.imp[t, k], 1.0)); co.append((self.exp[t, k], -1.0))
                add(co, self.L[t, z])

        # ---- reservoir: storage balance, output-flow relation, terminal volume
        dt = 3600.0 * self.agg / 1e6
        for k, rr in enumerate(RES):
            qser = inflow_series(rr["q"], self.T * self.agg, self.start, self.agg)
            self.qser = getattr(self, "qser", {})
            self.qser[k] = qser
            v0 = rr["vmin"] + rr["v0"] * (rr["vmax"] - rr["vmin"])
            add([(self.V[0, k], 1)], v0)
            for t in range(T - 1):
                add([(self.V[t + 1, k], 1), (self.V[t, k], -1),
                     (self.q[t, k], dt), (self.sp[t, k], dt)], qser[t] * dt)
            add([(self.V[T - 1, k], 1)], v0)
            qr = rr["cap"] * (np.mean(rr["q"]) * 8760.0) / (rr["twh"] * 1e6)
            self.qr = getattr(self, "qr", {})
            self.qr[k] = qr
            for t in range(T):
                if hydro_fixed:
                    add([(self.hr[t, k], 1)], min(rr["cap"], rr["cap"] * qser[t] / qr))
                else:
                    add([(self.hr[t, k], 1), (self.q[t, k], -rr["cap"] / qr)], 0.0)

        # ---- storage dynamics
        for k, zi in enumerate(sorted(STORAGE, key=lambda x: ZI[x])):
            p, e = STORAGE[zi]
            e0 = 0.5 * e
            add([(self.e[0, k], 1)], e0)
            for t in range(T - 1):
                add([(self.e[t + 1, k], 1), (self.e[t, k], -1),
                     (self.ch[t, k], -0.92 * self.agg), (self.dis[t, k], self.agg / 0.92)], 0.0)
            add([(self.e[T - 1, k], 1)], e0)

        # ---- inequality bounds (upper form)
        ub_rows, ub_cols, ub_vals, ub_rhs = [], [], [], []
        ur = 0

        def uadd(coefs, b):
            nonlocal ur
            for c, v in coefs:
                ub_rows.append(ur); ub_cols.append(c); ub_vals.append(v)
            ub_rhs.append(b); ur += 1

        for t in range(T):
            uadd([(self.g[t, 0], 1)], 600.0)
            for z in range(Z):
                uadd([(self.w[t, z], 1)], self.W[t, z])
                uadd([(self.s[t, z], 1)], self.S[t, z])
            for k, rr in enumerate(RES):
                uadd([(self.hr[t, k], 1)], rr["cap"])
                uadd([(self.q[t, k], 1)], 1.5 * self.qr[k])
            for z in range(Z):
                uadd([(self.ho[t, z], 1)], OTHER_HYDRO_CAP[ZONES[z]])
                uadd([(self.ls[t, z], 1)], self.L[t, z])
            for k, zi in enumerate(sorted(STORAGE, key=lambda x: ZI[x])):
                p, e = STORAGE[zi]
                uadd([(self.ch[t, k], 1)], p * storage_scale)
                uadd([(self.dis[t, k], 1)], p * storage_scale)
                uadd([(self.e[t, k], 1)], e * storage_scale)
                uadd([(self.ch[t, k], 1), (self.dis[t, k], 1)], p * storage_scale)
            for k, (zi, cap) in enumerate(EXT):
                uadd([(self.imp[t, k], 1)], cap * cap_scale)
                uadd([(self.exp[t, k], 1)], cap * cap_scale)
            for k, (z1, z2, cap) in enumerate(ARCS):
                c = 0.0 if no_internal else (1e6 if copper else cap * cap_scale)
                uadd([(self.f[t, k], 1)], c)
                uadd([(self.f[t, k], -1)], c)

        # ---- monthly energy budget for the aggregated remaining hydro
        # Month boundaries in hours.  The list is already cumulative; applying
        # cumsum again collapsed the year into five buckets and let the block
        # generate in winter outside its inflow-shaped budget.
        cum = np.array([0, 744, 1416, 2160, 2880, 3624, 4344, 5088, 5832, 6552, 7296, 8016, 8760])
        hour_mid = np.arange(T) * self.agg + self.start + self.agg / 2.0
        midx = np.searchsorted(cum, hour_mid, side="right") - 1
        tot_cap = sum(OTHER_HYDRO_CAP.values())
        for z in range(Z):
            if OTHER_HYDRO_CAP[ZONES[z]] <= 0:
                continue
            e_zone = OTHER_HYDRO_TWH * 1e6 * OTHER_HYDRO_CAP[ZONES[z]] / tot_cap
            for m in range(12):
                idx = np.where(midx == m)[0]
                if len(idx) == 0:
                    continue
                share = (1.0 / 12.0) if flat_hydro_budget else MONTH_W[m]
                uadd([(self.ho[t, z], self.agg) for t in idx], e_zone * share)

        # ---- bounds
        bounds = [(0, None)] * self.n
        # Reservoir storage must stay inside the physical range used to define
        # the initial fill; without this the LP can drain a reservoir below its
        # dead storage because the default lower bound is zero.
        for k, rr in enumerate(RES):
            for t in range(T):
                bounds[self.V[t, k]] = (rr["vmin"], rr["vmax"])
        for i in self.f.ravel():
            bounds[i] = (None, None)
        return self._linprog(rows, cols, vals, rhs, ub_rows, ub_cols, ub_vals, ub_rhs, bounds, hydro_fixed)

    def _linprog(self, rows, cols, vals, rhs, ub_rows, ub_cols, ub_vals, ub_rhs, bounds, hydro_fixed):
        T, Z = self.T, len(ZONES)
        c = np.zeros(self.n)
        c[self.g.ravel()] = COST_COAL
        c[self.ho.ravel()] = COST_HYDRO
        c[self.hr.ravel()] = COST_HYDRO
        c[self.imp.ravel()] = COST_IMPORT
        c[self.exp.ravel()] = -REV_EXPORT
        c[self.w.ravel()] -= PEN_CURT
        c[self.s.ravel()] -= PEN_CURT
        c[self.ls.ravel()] = PEN_SHED
        c[self.ch.ravel()] = COST_STOR
        c[self.dis.ravel()] = COST_STOR
        A_eq = coo_matrix((vals, (rows, cols)), shape=(len(rhs), self.n)).tocsr()
        A_ub = coo_matrix((ub_vals, (ub_rows, ub_cols)), shape=(len(ub_rhs), self.n)).tocsr()
        const = PEN_CURT * float(self.W.sum() + self.S.sum())
        res = linprog(c, A_ub=A_ub, b_ub=np.array(ub_rhs), A_eq=A_eq, b_eq=np.array(rhs),
                      bounds=bounds, method="highs", options={"presolve": True, "time_limit": 3600})
        if res.success:
            res.fun += const
        return res


def summarize(res, m):
    if not res.success:
        return {"success": False, "message": res.message}
    x = res.x
    kwh = m.agg * 1e-6
    T = m.T
    wind_used = x[m.w].sum(axis=0)
    pv_used = x[m.s].sum(axis=0)
    wind_av = m.W.sum(axis=0)
    pv_av = m.S.sum(axis=0)
    return {
        "success": True,
        "cost_bn_CNY": float(res.fun * m.agg * 1e-9),
        "load_TWh": float(m.L.sum() * kwh),
        "shed_TWh": float(x[m.ls].sum() * kwh),
        "curtail_TWh": float((m.W.sum() - x[m.w].sum() + m.S.sum() - x[m.s].sum()) * kwh),
        "re_avail_TWh": float((m.W.sum() + m.S.sum()) * kwh),
        "re_used_TWh": float((wind_used.sum() + pv_used.sum()) * kwh),
        "wind_used_TWh": float(wind_used.sum() * kwh),
        "pv_used_TWh": float(pv_used.sum() * kwh),
        "hydro_TWh": float((x[m.hr].sum() + x[m.ho].sum()) * kwh),
        "coal_TWh": float(x[m.g].sum() * kwh),
        "import_TWh": float(x[m.imp].sum() * kwh),
        "export_TWh": float(x[m.exp].sum() * kwh),
        "storage_through_TWh": float(x[m.ch].sum() * kwh),
        "accommodation": float((wind_used.sum() + pv_used.sum()) / (m.W.sum() + m.S.sum())),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=int, default=168)
    ap.add_argument("--case", default="base")
    ap.add_argument("--out", default="")
    ap.add_argument("--load-scale", type=float, default=1.0)
    ap.add_argument("--cap-scale", type=float, default=1.0)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--agg", type=int, default=1)
    args = ap.parse_args()
    m = Model(args.hours, args.case, load_scale=args.load_scale, start=args.start, agg=args.agg)
    kw = dict(cap_scale=args.cap_scale, storage_scale=1.0)
    if args.case == "independent":
        kw["no_internal"] = True
    elif args.case == "copper":
        kw["copper"] = True
    elif args.case == "no_hydro":
        kw["hydro_fixed"] = True
    elif args.case == "storage2":
        kw["storage_scale"] = 2.0
    res = m.solve(**kw)
    out = summarize(res, m)
    out["case"] = args.case
    out["hours"] = args.hours
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if args.out:
        json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
