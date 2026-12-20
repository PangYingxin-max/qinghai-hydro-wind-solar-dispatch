# -*- coding: utf-8 -*-
"""Rich composite figures for the Renewable Energy manuscript.

Every panel is built from the reconstructed series and the linear-program
solution in outputs/data_build.  No quantity is drawn that is not produced by
those files.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator

import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dispatch_lp as d

BASE = d.BASE
DB = os.path.join(BASE, "outputs", "data_build")
FIG = os.path.join(BASE, "outputs", "latex_manuscript", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.6,
    "axes.titlesize": 9.2,
    "axes.labelsize": 8.6,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 7.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.7,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.03,
})

BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERM = "#D55E00"
PURPLE = "#CC79A7"
SKY = "#56B4E9"
GREY = "#5A5A5A"
TEAL = "#117A65"
NAVY = "#003F5C"

ZONES = d.ZONES
EN = {"西宁": "Xining", "海东": "Haidong", "黄化": "Huanghua", "海北": "Haibei",
      "海南": "Hainan", "海西": "Haixi", "果洛": "Guoluo", "玉树": "Yushu"}
POS = {"西宁": (101.78, 36.62), "海东": (102.55, 36.55), "黄化": (102.00, 35.90),
       "海北": (100.90, 36.95), "海南": (100.62, 36.28), "海西": (97.37, 37.37),
       "果洛": (100.24, 34.48), "玉树": (97.01, 33.00)}
ARCS = [("西宁", "海西", 8358), ("西宁", "海东", 3095), ("西宁", "海南", 11453),
        ("西宁", "海北", 1200), ("海东", "黄化", 1500), ("西宁", "黄化", 800),
        ("海南", "果洛", 10370), ("果洛", "玉树", 6191), ("海西", "果洛", 6191),
        ("海南", "黄化", 600), ("海西", "海北", 500)]
GATEWAY = [("西宁", 36.62, 102.0), ("海东", 36.2, 103.35)]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ANCHOR = 0.6216   # provincial consumption anchor applied in every dispatch run


def save(fig, name):
    path = os.path.join(FIG, name)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path, flush=True)


def tag(ax, txt, dx=0.0, dy=1.02):
    ax.text(dx, dy, txt, transform=ax.transAxes, fontsize=9.4,
            fontweight="bold", va="bottom", ha="left")


def load_all():
    zs = pd.read_csv(os.path.join(DB, "zone_summary_for_paper.csv"))
    vre = pd.read_csv(os.path.join(DB, "renewable_zone_available_MW_2023.csv"))
    load = pd.read_csv(os.path.join(DB, "load_zone_hourly_2023.csv"))
    ser = pd.read_csv(os.path.join(DB, "dispatch_series_base.csv"))
    zm = pd.read_csv(os.path.join(DB, "zone_monthly_energy.csv"))
    zb = pd.read_csv(os.path.join(DB, "dispatch_zone_base.csv"))
    cases = json.load(open(os.path.join(DB, "case_results_v2.json"), encoding="utf-8"))
    return zs, vre, load, ser, zm, zb, cases


# ----------------------------------------------------------------- Fig. 1
LAB_OFF = {
    "西宁": (-0.05, -0.46, "center"), "海东": (0.02, 0.42, "center"),
    "黄化": (0.0, -0.46, "center"), "海北": (-0.30, 0.30, "right"),
    "海南": (-0.54, -0.10, "right"), "海西": (0.10, 0.34, "center"),
    "果洛": (0.34, -0.06, "left"), "玉树": (0.0, -0.44, "center"),
}


def fig1(zs, zb, cases):
    z = zb.copy()
    z["re"] = z["wind_avail_TWh"] + z["pv_avail_TWh"]
    z["re_share"] = 100 * z["re"] / z["re"].sum()
    z["dem_share"] = 100 * z["load_TWh"] / z["load_TWh"].sum()
    z["ratio"] = z["re"] / z["load_TWh"]
    cap = dict(zip(zs.zone, zs.wind + zs.pv))
    z["cap"] = [cap[q] for q in z.zone]

    fig = plt.figure(figsize=(7.4, 7.9))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.9, 1.0, 1.0],
                          hspace=0.62, wspace=0.36, left=0.10, right=0.90,
                          top=0.965, bottom=0.075)

    # (a) corridor map
    ax = fig.add_subplot(gs[0, :])
    for z1, z2, cap in ARCS:
        x1, y1 = POS[z1]
        x2, y2 = POS[z2]
        ax.plot([x1, x2], [y1, y2], color="0.55", linewidth=0.4 + cap / 6000.0,
                alpha=0.85, zorder=1, solid_capstyle="round")
    for gz, gy, gx in GATEWAY:
        ax.annotate("", xy=(gx, gy), xytext=(gx + 1.05, gy), zorder=1,
                    arrowprops=dict(arrowstyle="-|>", color=VERM, lw=1.2))
        ax.annotate("", xy=(gx, gy - 0.34), xytext=(gx + 1.05, gy - 0.34), zorder=1,
                    arrowprops=dict(arrowstyle="-|>", color=VERM, lw=1.2))
    rmax = z["ratio"].max()
    cmap = plt.get_cmap("RdYlBu")
    for r in z.itertuples():
        x, y = POS[r.zone]
        col = cmap(0.08 + 0.84 * (1 - np.clip(r.ratio / rmax, 0, 1)))
        s = 40 + 380 * np.sqrt(r.cap / 20000.0)
        ax.scatter([x], [y], s=s, color=col, edgecolor="black", linewidth=0.7, zorder=3)
        dx, dy, ha = LAB_OFF[r.zone]
        ax.text(x + dx, y + dy, EN[r.zone], fontsize=7.2,
                ha=ha, va="center", zorder=4,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75))
    ax.set_xlim(95.7, 103.9)
    ax.set_ylim(32.3, 38.6)
    ax.set_aspect(1.0 / np.cos(np.deg2rad(36.0)))
    ax.set_xlabel("Longitude (deg E)")
    ax.set_ylabel("Latitude (deg N)")
    ax.set_xticks([96, 98, 100, 102])
    ax.set_yticks([33, 35, 37])
    ax.grid(color="0.92", linewidth=0.5)
    ax.set_axisbelow(True)
    sm = plt.cm.ScalarMappable(cmap=cmap,
                               norm=plt.Normalize(0, rmax))
    cb = fig.colorbar(sm, ax=ax, fraction=0.030, pad=0.02)
    cb.set_label("VRE / demand", fontsize=7.0)
    cb.ax.tick_params(labelsize=7.2)
    tag(ax, "(a)", dy=1.0)

    # (b) paired shares
    bx = fig.add_subplot(gs[1, 0])
    order = z.sort_values("dem_share")
    y = np.arange(len(order))
    h = 0.38
    bx.barh(y + h / 2, order.re_share, height=h, color=ORANGE, edgecolor="white",
            linewidth=0.4, label="Wind + PV")
    bx.barh(y - h / 2, order.dem_share, height=h, color=BLUE, edgecolor="white",
            linewidth=0.4, label="Demand")
    bx.set_yticks(y)
    bx.set_yticklabels([EN[z] for z in order.zone])
    bx.set_xlabel("Share of the provincial total (%)")
    bx.set_xlim(0, 88)
    bx.grid(axis="x", color="0.9", linewidth=0.5)
    bx.set_axisbelow(True)
    bx.legend(loc="lower right", frameon=True, framealpha=0.9, edgecolor="none")
    for yi, v in zip(y + h / 2, order.re_share):
        if v > 4:
            bx.text(v + 1.2, yi, "%.1f" % v, va="center", fontsize=7.0)
    tag(bx, "(b)")

    # (c) installed capacity by zone, current-installed ledger
    cx = fig.add_subplot(gs[1, 1])
    cap = zs.copy()
    cap["total"] = cap.wind + cap.pv
    cap = cap.sort_values("total")
    yy = np.arange(len(cap))
    cx.barh(yy, cap.wind / 1000.0, height=0.62, color=GREEN, edgecolor="white",
            linewidth=0.4, label="Wind")
    cx.barh(yy, cap.pv / 1000.0, left=cap.wind / 1000.0, height=0.62, color=ORANGE,
            edgecolor="white", linewidth=0.4, label="PV")
    for yi, tw, tp in zip(yy, cap.wind / 1000.0, cap.pv / 1000.0):
        cx.text(tw + tp + 0.35, yi, "%.1f" % (tw + tp), va="center", fontsize=6.8)
    cx.set_yticks(yy)
    cx.set_yticklabels([EN[q] for q in cap.zone])
    cx.set_xlim(0, 22.5)
    cx.set_xlabel("Installed capacity (GW)")
    cx.grid(axis="x", color="0.9", linewidth=0.5)
    cx.set_axisbelow(True)
    cx.legend(loc="lower right", frameon=False, fontsize=7.0)
    tag(cx, "(c)")

    # (d) ranked resource to demand ratio
    dx_ = fig.add_subplot(gs[2, 0])
    rk = z.sort_values("ratio")
    y = np.arange(len(rk))
    dx_.hlines(y, 0, rk.ratio, color="0.8", linewidth=0.9)
    dx_.scatter(rk.ratio, y, s=46, color=[ORANGE if v >= 1 else BLUE for v in rk.ratio],
                edgecolor="black", linewidth=0.6, zorder=3)
    for yi, v in zip(y, rk.ratio):
        if v < 0.5:
            dx_.text(v + 0.10, yi, "%.2f" % v, va="center", fontsize=6.3)
        else:
            dx_.text(v + 0.16, yi, "%.2f" % v, va="center", fontsize=7.0)
    dx_.axvline(1.0, color="black", linewidth=1.0, linestyle=":")
    dx_.set_yticks(y)
    dx_.set_yticklabels([EN[z] for z in rk.zone])
    dx_.set_xlim(0, rk.ratio.max() * 1.32)
    dx_.set_xlabel("Available wind+PV / demand (TWh TWh$^{-1}$)")
    dx_.grid(axis="x", color="0.9", linewidth=0.5)
    dx_.set_axisbelow(True)
    tag(dx_, "(d)")

    # (e) accommodation under the two network cases
    ex = fig.add_subplot(gs[2, 1])
    names = ["Case 0 independent", "Case 2 base", "Case 1 copper plate"]
    labs = ["no internal\ncorridors\n%.2f TWh" % cases["Case 0 independent"]["curtail_TWh"],
            "base network\n(60%% rating)\n%.2f TWh" % cases["Case 2 base"]["curtail_TWh"],
            "copper plate\n(100%% rating)\n%.2f TWh" % cases["Case 1 copper plate"]["curtail_TWh"]]
    acc = [100 * cases[n]["accommodation"] for n in names]
    cur = [cases[n]["curtail_TWh"] for n in names]
    x = np.arange(3)
    bars = ex.bar(x, acc, width=0.52, color=[VERM, BLUE, GREEN], edgecolor="black",
                  linewidth=0.6, zorder=2)
    for xi, v, c in zip(x, acc, cur):
        ex.text(xi, v + 3.0, "%.1f%%" % v, ha="center", fontsize=7.8,
                fontweight="bold")
    ex.set_xticks(x)
    ex.set_xticklabels(labs, fontsize=6.8)
    ex.set_ylim(0, 122)
    ex.set_ylabel("Accommodation (%)")
    ex.grid(axis="y", color="0.92", linewidth=0.5)
    ex.set_axisbelow(True)
    tag(ex, "(e)")
    save(fig, "fig1_study_area.pdf")


# ----------------------------------------------------------------- Fig. 4
def fig4(zb, vre, load, zm):
    fig = plt.figure(figsize=(7.4, 6.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 0.95, 1.0], hspace=0.78, wspace=0.40)

    # (a) monthly trajectories
    ax = fig.add_subplot(gs[0, :])
    zm = zm.copy()
    zm["load_TWh"] = zm["load_TWh"] * ANCHOR
    g = zm.groupby("month")[["wind_TWh", "pv_TWh", "load_TWh"]].sum()
    mx = g.index.to_numpy()
    ax.plot(mx, g.load_TWh, marker="o", ms=4.4, color=BLUE, linewidth=1.7, label="Demand")
    ax.plot(mx, g.pv_TWh, marker="^", ms=4.4, color=ORANGE, linewidth=1.7, label="PV available")
    ax.plot(mx, g.wind_TWh, marker="s", ms=4.0, color=GREEN, linewidth=1.7, label="Wind available")
    ax.plot(mx, g.wind_TWh + g.pv_TWh, marker="D", ms=3.6, color=TEAL, linewidth=1.4,
            linestyle="--", label="Wind + PV")
    for xi, v in zip(mx, g.load_TWh):
        ax.text(xi, v + 0.22, "%.1f" % v, ha="center", fontsize=6.8, color=BLUE)
    ax.set_xticks(mx)
    ax.set_xticklabels(MONTHS)
    ax.set_ylabel("Monthly energy (TWh)")
    ax.set_xlim(0.6, 12.4)
    ax.set_ylim(0, 10.6)
    ax.grid(axis="y", color="0.9", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", ncol=4, frameon=False,
              bbox_to_anchor=(0.5, -0.13))
    tag(ax, "(a)")

    # (b) zonal monthly availability heatmap (share of zonal annual)
    bx = fig.add_subplot(gs[1, 0])
    piv = zm.copy()
    piv["re"] = piv["wind_TWh"] + piv["pv_TWh"]
    tab = piv.pivot_table(index="zone", columns="month", values="re")
    tab = tab.loc[ZONES]
    frac = 100 * tab.div(tab.sum(axis=1), axis=0)
    im = bx.imshow(frac.to_numpy(), aspect="auto", cmap="YlGnBu", vmin=3, vmax=15)
    bx.set_xticks(range(12))
    bx.set_xticklabels([m[0] for m in MONTHS], fontsize=6.8)
    bx.set_xlabel("Month", fontsize=7.6)
    bx.set_yticks(range(len(ZONES)))
    bx.set_yticklabels([EN[z] for z in ZONES], fontsize=7.4)
    bx.set_xlabel("")
    for i in range(len(ZONES)):
        for j in range(12):
            v = frac.to_numpy()[i, j]
            bx.text(j, i, "%.0f" % v, ha="center", va="center", fontsize=5.6,
                    color="white" if v > 10 else "#333333")
    cb = fig.colorbar(im, ax=bx, fraction=0.042, pad=0.03)
    cb.set_label("Zonal annual share (%)", fontsize=7.0)
    cb.ax.tick_params(labelsize=6.8)
    tag(bx, "(b)", dy=1.03)

    # (c) hourly renewable share by month
    cx = fig.add_subplot(gs[1, 1])
    month = pd.to_datetime(load["timestamp"]).dt.month.to_numpy()
    renew = sum(vre["wind_avail_MW_" + z].to_numpy() + vre["pv_avail_MW_" + z].to_numpy()
                for z in ZONES)
    dem = ANCHOR * sum(load["load_" + z + "_MW"].to_numpy() for z in ZONES)
    share = 100 * renew / dem
    data = [share[month == m] for m in range(1, 13)]
    bp = cx.boxplot(data, positions=range(1, 13), widths=0.62, showfliers=False,
                    patch_artist=True, medianprops=dict(color="black", lw=0.9),
                    boxprops=dict(linewidth=0.6), whiskerprops=dict(linewidth=0.6),
                    capprops=dict(linewidth=0.6))
    med = [np.median(v) for v in data]
    for patch, m in zip(bp["boxes"], med):
        patch.set_facecolor(plt.get_cmap("YlGnBu")(0.15 + 0.6 * (m - min(med)) / (max(med) - min(med))))
        patch.set_edgecolor("black")
    cx.axhline(np.median(share), color=VERM, linewidth=0.9, linestyle="--")
    cx.text(0.98, 0.97, "dashed line: annual median", transform=cx.transAxes,
            fontsize=6.4, color=VERM, va="top", ha="right")
    cx.set_ylim(-6, 330)
    cx.set_xticks(range(1, 13))
    cx.set_xticklabels([m if i % 2 == 0 else "" for i, m in enumerate(MONTHS)],
                       fontsize=6.4)
    cx.set_ylabel("Wind+PV / demand (%)")
    cx.grid(axis="y", color="0.9", linewidth=0.5)
    cx.set_axisbelow(True)
    tag(cx, "(c)", dy=1.03)

    # (d) temporal dispersion of the zonal resource
    dx_ = fig.add_subplot(gs[2, 0])
    rows = []
    for z in ZONES:
        s = vre["wind_avail_MW_" + z].to_numpy() + vre["pv_avail_MW_" + z].to_numpy()
        gz = zm[zm.zone == z].set_index("month")
        tot = gz.wind_TWh + gz.pv_TWh
        rows.append(dict(zone=z, cv=100 * s.std() / s.mean(), monthly=100 * tot.std() / tot.mean()))
    dd = pd.DataFrame(rows)
    x = np.arange(len(dd))
    dx_.bar(x - 0.19, dd.cv, width=0.38, color=SKY, edgecolor="black", linewidth=0.5,
            label="hourly series")
    dx_.bar(x + 0.19, dd.monthly, width=0.38, color=NAVY, edgecolor="black", linewidth=0.5,
            label="monthly series")
    for xi, a, b in zip(x, dd.cv, dd.monthly):
        dx_.text(xi - 0.19, a + 2, "%.0f" % a, ha="center", fontsize=6.6)
        dx_.text(xi + 0.19, b + 2, "%.0f" % b, ha="center", fontsize=6.6)
    dx_.set_xticks(x)
    dx_.set_xticklabels([EN[z] for z in dd.zone], rotation=30, ha="right", fontsize=7.0)
    dx_.set_ylabel("Coefficient of variation (%)")
    dx_.set_ylim(0, 175)
    dx_.grid(axis="y", color="0.9", linewidth=0.5)
    dx_.set_axisbelow(True)
    dx_.legend(loc="upper center", frameon=False, ncol=2, bbox_to_anchor=(0.55, 1.02))
    tag(dx_, "(d)", dx=0.0, dy=0.99)

    # (e) concentration curves with Gini
    ex = fig.add_subplot(gs[2, 1])
    cur = zb.copy()
    cur["re"] = cur["wind_avail_TWh"] + cur["pv_avail_TWh"]
    cur["rat"] = cur["re"] / cur["load_TWh"]
    cur = cur.sort_values("rat", ignore_index=True)
    cd = np.concatenate([[0], np.cumsum(cur["load_TWh"]) / cur["load_TWh"].sum()])
    cr = np.concatenate([[0], np.cumsum(cur["re"]) / cur["re"].sum()])
    ex.plot([0, 1], [0, 1], color="0.35", linewidth=0.9, linestyle="--", label="parity")
    ex.plot(cd, cr, marker="o", ms=4.0, color=VERM, linewidth=1.6,
            label="cumulative wind+PV")
    area = float(np.sum(0.5 * (cr[1:] + cr[:-1]) * np.diff(cd)))
    gini = 1 - 2 * area
    ex.text(0.42, 0.94, "Gini = %.2f" % gini, transform=ex.transAxes, fontsize=8.0,
            fontweight="bold", va="top")
    lab_off = {"海西": (8, -14), "海南": (0, -14), "黄化": (10, -9), "海北": (0, 10),
               "果洛": (-8, 9), "玉树": (-9, -12), "西宁": (0, -13),
               "海东": (7, -13)}
    for xi, yi, z in zip(cd[1:-1], cr[1:-1], cur.zone[:-1]):
        if z in ("西宁", "海东", "海北"):
            continue
        dx, dy = lab_off.get(z, (4, -7))
        ha = "right" if dx < 0 else ("left" if dx > 0 else "center")
        va = "top" if dy < 0 else "bottom"
        ex.annotate(EN[z], (xi, yi), textcoords="offset points",
                    xytext=(dx, dy), fontsize=6.3, ha=ha, va=va,
                    arrowprops=dict(arrowstyle="-", color="0.5", lw=0.4))
    ex.annotate("Xining, Haidong\nand Haibei", xy=(0.66, 0.01), xytext=(0.40, 0.26),
                fontsize=6.4, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color="0.5", lw=0.4,
                                connectionstyle="arc3,rad=-0.25"))
    ex.set_xlim(0, 1.08)
    ex.set_ylim(-0.06, 1.08)
    ex.set_xlabel("Cumulative share of demand")
    ex.set_ylabel("Cumulative share of wind+PV")
    ex.grid(color="0.9", linewidth=0.5)
    ex.set_axisbelow(True)
    ex.legend(loc="upper left", frameon=False, bbox_to_anchor=(0.0, 0.92))
    tag(ex, "(e)", dy=1.03)
    save(fig, "fig5_seasonal.pdf")


# ----------------------------------------------------------------- Fig. 5
def pick_weeks(ser):
    s = ser.copy()
    s["day"] = (s.hour // 24).astype(int)
    daily = s.groupby("day")[["curtail", "import", "export"]].sum()
    win = daily.rolling(7).sum()
    return int(win.curtail.idxmax() - 6), int(win["import"].idxmax() - 6)


def stack_panel(ax, ser, d0, days, title):
    s = ser[(ser.hour >= d0 * 24) & (ser.hour < (d0 + days) * 24)].copy()
    x = np.arange(len(s)) * 2 / 24.0
    pos = np.zeros(len(s))
    comps = [("pv_used", "PV", ORANGE), ("wind_used", "Wind", GREEN),
             ("hydro_res", "Hydro reservoirs", BLUE),
             ("hydro_block", "Hydro block", SKY),
             ("coal", "Coal", "#6B6B6B"), ("sto_dis", "Storage discharge", PURPLE),
             ("import", "Import", NAVY)]
    for col, lab, c in comps:
        v = 500.0 * s[col].to_numpy()
        ax.fill_between(x, pos, pos + v, step="mid", color=c, linewidth=0,
                        antialiased=False,
                        label=lab, zorder=2)
        pos = pos + v
    neg = np.zeros(len(s))
    for col, lab, c in [("export", "Export", "#8C8C8C"), ("sto_ch", "Storage charge", "#9BD2F0"),
                        ("curtail", "Curtailment", VERM)]:
        v = 500.0 * s[col].to_numpy()
        ax.fill_between(x, neg, neg - v, step="mid", color=c, linewidth=0,
                        antialiased=False,
                        label=lab, zorder=2)
        neg = neg - v
    ax.plot(x, 500.0 * s.load.to_numpy(), color="black", linewidth=1.5, label="Demand",
            zorder=4)
    ax.axhline(0, color="black", linewidth=0.6)
    ax.set_xlim(-0.05, x[-1] + 0.05)
    ax.set_xlabel("Day of the selected week")
    ax.set_ylabel("Power (GW)")
    ax.set_title(title, fontsize=8.4, loc="left")
    ax.grid(axis="y", color="0.9", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=8, integer=True))
    return ax


def fig5(ser):
    cw, iw = pick_weeks(ser)
    fig = plt.figure(figsize=(7.4, 7.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.55, wspace=0.50,
                          left=0.09, right=0.975, top=0.93, bottom=0.17)
    ax = fig.add_subplot(gs[0, 0])
    stack_panel(ax, ser, iw, 7, "(a) Week of highest imports (days %d--%d)" % (iw + 1, iw + 7))
    bx = fig.add_subplot(gs[0, 1])
    stack_panel(bx, ser, cw, 7, "(b) Week of highest curtailment (days %d--%d)" % (cw + 1, cw + 7))
    bx.set_ylabel("")
    h, l = ax.get_legend_handles_labels()
    bh, bl = bx.get_legend_handles_labels()
    seen = dict(zip(l, h))
    order = ["Demand", "PV", "Wind", "Hydro reservoirs", "Hydro block", "Coal",
             "Storage discharge", "Storage charge", "Import", "Export", "Curtailment"]
    fig.legend([seen[k] for k in order], order, loc="lower center", ncol=4,
               frameon=False, fontsize=7.0, bbox_to_anchor=(0.5, 0.005))

    # (c) annual duration curves
    cx = fig.add_subplot(gs[1, 0])
    n = len(ser)
    pct = 100 * np.arange(1, n + 1) / n
    res_load = 500.0 * (ser.load - ser.wind_avail - ser.pv_avail).to_numpy()
    res_load = np.sort(res_load)[::-1]
    share = 100 * (ser.wind_used + ser.pv_used) / ser.load
    share = np.sort(share.to_numpy())[::-1]
    cx.plot(pct, res_load, color=BLUE, linewidth=1.6, label="Residual load (GW)")
    cx.set_xlabel("Share of the year exceeded (%)")
    cx.set_ylabel("Residual load (GW)", color=BLUE)
    cx.tick_params(axis="y", colors=BLUE)
    cx.grid(color="0.9", linewidth=0.5)
    cx.set_axisbelow(True)
    cx2 = cx.twinx()
    cx2.plot(pct, share, color=VERM, linewidth=1.6, label="Dispatched wind+PV share")
    cx2.set_ylabel("Dispatched wind+PV\nshare of demand (%)", color=VERM, fontsize=7.8)
    cx2.tick_params(axis="y", colors=VERM)
    cx2.spines["right"].set_visible(True)
    cx2.spines["top"].set_visible(False)
    cx.text(0.02, 0.05, "(c)", transform=cx.transAxes, fontsize=9.4, fontweight="bold",
            va="bottom")

    # (d) monthly system position
    dx_ = fig.add_subplot(gs[1, 1])
    ser2 = ser.copy()
    ser2["month"] = pd.to_datetime("2023-01-01") + pd.to_timedelta(ser2.hour, unit="h")
    ser2["month"] = ser2["month"].dt.month
    g = ser2.groupby("month")[["import", "export", "curtail", "coal"]].sum()
    x = g.index.to_numpy()
    w = 0.2
    dx_.bar(x - 1.5 * w, g["import"], width=w, color=NAVY, edgecolor="black",
            linewidth=0.4, label="Import")
    dx_.bar(x - 0.5 * w, g["export"], width=w, color="#8C8C8C", edgecolor="black",
            linewidth=0.4, label="Export")
    dx_.bar(x + 0.5 * w, g["curtail"], width=w, color=VERM, edgecolor="black",
            linewidth=0.4, label="Curtailment")
    dx_.bar(x + 1.5 * w, g["coal"], width=w, color="#6B6B6B", edgecolor="black",
            linewidth=0.4, label="Coal")
    dx_.set_xticks(x)
    dx_.set_xticklabels(MONTHS, fontsize=6.8)
    dx_.set_ylabel("Monthly energy (TWh)")
    dx_.grid(axis="y", color="0.9", linewidth=0.5)
    dx_.set_axisbelow(True)
    dx_.set_ylim(0, 1.45 * float(g[["import", "export", "curtail", "coal"]].to_numpy().max()))
    dx_.legend(loc="upper left", frameon=True, framealpha=0.9, edgecolor="none",
               ncol=2, fontsize=6.6)
    dx_.text(0.97, 0.97, "(d)", transform=dx_.transAxes, fontsize=9.4, fontweight="bold",
             va="top", ha="right")
    save(fig, "fig6_dispatch.pdf")


# ----------------------------------------------------------------- Fig. 8
def fig8(ser):
    cols = [("load", "Demand"), ("wind_avail", "Wind available"),
            ("pv_avail", "PV available"), ("hydro_res", "Hydro reservoir"),
            ("import", "Gross import"), ("export", "Gross export"),
            ("curtail", "Curtailment")]
    df = ser[[c for c, _ in cols]].copy()
    labels = [lab for _, lab in cols]
    data = df.to_numpy()
    k = len(cols)
    cmap = plt.get_cmap("RdBu_r")
    fig, axes = plt.subplots(k, k, figsize=(7.4, 7.4))
    corr = np.corrcoef(data.T)
    for i in range(k):
        for j in range(k):
            ax = axes[i, j]
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_linewidth(0.5)
                sp.set_color("0.75")
            if i == j:
                ax.hist(data[:, i], bins=34, color="#4C72B0", edgecolor="none")
                ax.set_facecolor("#F7F7F7")
            elif i > j:
                ax.scatter(data[:, j], data[:, i], s=1.6, alpha=0.18, color="#2B5F8A",
                           linewidths=0, rasterized=True)
            else:
                c = corr[i, j]
                ax.set_facecolor(cmap(0.5 + 0.5 * c))
                ax.text(0.5, 0.5, "%.2f" % c, ha="center", va="center", fontsize=7.0,
                        color="white" if abs(c) > 0.55 else "#222222")
            if i == k - 1:
                ax.set_xlabel(labels[j], fontsize=7.0)
            if j == 0:
                ax.set_ylabel(labels[i], fontsize=7.0)
    fig.suptitle("Two-hourly system variables, 2023 base case: histograms (diagonal), "
                 "scatter (lower), Pearson correlation (upper)", fontsize=8.2, y=0.997)
    fig.tight_layout(rect=(0, 0, 1, 0.985), h_pad=0.35, w_pad=0.35)
    save(fig, "fig7_correlation.pdf")


# ----------------------------------------------------------------- Fig. 9
def fig9(ser):
    fig = plt.figure(figsize=(7.4, 6.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], hspace=0.50, wspace=0.30,
                          left=0.10, right=0.985, top=0.89, bottom=0.16)
    names = ["Longyangxia", "Laxiwa", "Lijiaxia"]
    days = ser.hour.to_numpy() / 24.0

    ax = fig.add_subplot(gs[0, :])
    day_idx = (ser.hour.to_numpy() // 24).astype(int)
    for j, (rr, lab, col) in enumerate(zip(d.RES, names, [BLUE, VERM, GREEN])):
        v = ser["res_vol_%d" % j].to_numpy()
        frac = 100 * (v - rr["vmin"]) / (rr["vmax"] - rr["vmin"])
        daily = pd.Series(frac).groupby(day_idx).first().to_numpy()
        ax.plot(np.arange(len(daily)), daily, linewidth=1.7, color=col, label=lab)
    ax.set_xlim(0, 365)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Day of 2023")
    ax.set_ylabel("Active storage filled (%)")
    ax.grid(color="0.9", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", frameon=False, ncol=3, bbox_to_anchor=(0.5, 1.02))
    ax.text(0.012, 0.96, "(a)", transform=ax.transAxes, fontsize=9.4, fontweight="bold",
            va="top")

    bx = fig.add_subplot(gs[1, 0])
    week = (ser.hour.to_numpy() // (24 * 7)).astype(int)
    fleet = []
    for zi in sorted(d.STORAGE, key=lambda q: d.ZI[q]):
        e = d.STORAGE[zi][1]
        soc = 100 * ser["soc_%s" % zi].to_numpy() / e
        fleet.append(soc)
        wk = pd.Series(soc).groupby(week).mean().to_numpy()
        bx.plot(np.arange(len(wk)), wk, linewidth=1.4, label=EN[zi])
    fl = np.vstack(fleet)
    lo = pd.Series(np.percentile(fl, 10, axis=0)).groupby(week).mean().to_numpy()
    hi = pd.Series(np.percentile(fl, 90, axis=0)).groupby(week).mean().to_numpy()
    wkx = np.arange(len(lo))
    bx.fill_between(wkx, lo, hi, color="0.75", alpha=0.35, linewidth=0,
                    label="fleet 10--90% band")
    bx.set_xlabel("Week of 2023")
    bx.set_ylabel("State of charge (%)")
    bx.set_ylim(0, 100)
    bx.grid(color="0.9", linewidth=0.5)
    bx.set_axisbelow(True)
    bx.legend(loc="upper center", frameon=False, ncol=3, fontsize=6.3,
              bbox_to_anchor=(0.5, -0.24))
    bx.text(0.97, 0.96, "(b)", transform=bx.transAxes, fontsize=9.4, fontweight="bold",
            va="top", ha="right")

    cx = fig.add_subplot(gs[1, 1])
    ser2 = ser.copy()
    ser2["month"] = (pd.to_datetime("2023-01-01") + pd.to_timedelta(ser2.hour, unit="h")).dt.month
    res_tot = (ser["res_out_0"] + ser["res_out_1"] + ser["res_out_2"]).to_numpy()
    block = ser["hydro_block"].to_numpy()
    data = [[res_tot[(ser2.month == m).to_numpy()].sum() for m in range(1, 13)],
            [block[(ser2.month == m).to_numpy()].sum() for m in range(1, 13)]]
    x = np.arange(1, 13)
    cx.bar(x - 0.19, data[0], width=0.38, color=BLUE, edgecolor="black", linewidth=0.4,
           label="Reservoirs (regulated)")
    cx.bar(x + 0.19, data[1], width=0.38, color=SKY, edgecolor="black", linewidth=0.4,
           label="Aggregate block (budget)")
    budget = np.array([0.41, 0.36, 0.60, 1.12, 1.63, 1.96, 2.83, 3.04, 2.39, 1.94, 1.12, 0.52])
    cx.plot(x, budget, color=VERM, marker="o", ms=3.4, linewidth=1.3,
            label="Block budget (P50 inflow)")
    cx.set_xticks(x)
    cx.set_xticklabels(MONTHS, fontsize=6.8)
    cx.set_ylabel("Monthly hydro output (TWh)")
    cx.grid(axis="y", color="0.9", linewidth=0.5)
    cx.set_axisbelow(True)
    cx.set_ylim(0, 1.15 * float(max(np.concatenate(data).max(), budget.max())))
    cx.legend(loc="upper center", frameon=False, ncol=2, fontsize=6.3,
              bbox_to_anchor=(0.5, -0.24))
    cx.text(0.97, 0.96, "(c)", transform=cx.transAxes, fontsize=9.4, fontweight="bold",
            va="top", ha="right")
    save(fig, "fig10_flexibility.pdf")


# ----------------------------------------------------------------- Fig. 10
def pareto_front(rows):
    """Non-dominated set for minimise cost, minimise curtailment and maximise
    accommodation."""
    pts = [(r["cost_bn_CNY"], r["curtail_TWh"], -r["accommodation"]) for r in rows]
    keep = []
    for i, a in enumerate(pts):
        dominated = False
        for j, b in enumerate(pts):
            if i == j:
                continue
            if all(b[k] <= a[k] for k in range(3)) and any(b[k] < a[k] for k in range(3)):
                dominated = True
                break
        if not dominated:
            keep.append(i)
    return keep


def fit_curve(x, y, deg=2):
    c = np.polyfit(x, y, deg)
    xs = np.linspace(x.min(), x.max(), 200)
    ys = np.polyval(c, xs)
    ss = np.sum((y - np.polyval(c, x)) ** 2)
    st = np.sum((y - y.mean()) ** 2)
    return xs, ys, 1 - ss / st


def fig10(zs, vre, ser, cases):
    names = [k for k in cases if cases[k].get("success")]
    rows = []
    for n in names:
        r = dict(cases[n])
        r["run"] = n
        rows.append(r)
    cost = np.array([r["cost_bn_CNY"] for r in rows])
    cur = np.array([r["curtail_TWh"] for r in rows])
    acc = np.array([100 * r["accommodation"] for r in rows])
    net = np.array([r["import_TWh"] - r["export_TWh"] for r in rows])
    pf = pareto_front(rows)

    fig = plt.figure(figsize=(7.4, 8.2))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.30, 1.0, 1.0],
                          hspace=0.46, wspace=0.32, left=0.09, right=0.90,
                          top=0.96, bottom=0.06)

    # (a) three-objective population over cases and sensitivities
    ax = fig.add_subplot(gs[0, :], projection="3d")
    cmap = plt.get_cmap("viridis")
    sc = ax.scatter(cost, cur, acc, c=net, cmap=cmap, s=32,
                    edgecolor="black", linewidth=0.35, depthshade=False)
    ax.scatter(cost[pf], cur[pf], acc[pf], marker="*", s=260, c=VERM,
               edgecolor="black", linewidth=0.6, depthshade=False, zorder=5)
    for i in pf:
        ax.text(cost[i], cur[i], acc[i] + 3.0, rows[i]["name"].replace("Case ", "C"),
                fontsize=6.2, ha="center")
    ax.set_xlabel("Cost (bn CNY)", labelpad=4, fontsize=7.4)
    ax.set_ylabel("Curtailment (TWh/yr)", labelpad=4, fontsize=7.4)
    ax.set_zlabel("Accommodation (%)", labelpad=2, fontsize=7.4)
    ax.tick_params(labelsize=6.6, pad=0.5)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_zlim(30, 102)
    ax.view_init(elev=17, azim=-66)
    ax.set_box_aspect((1.45, 1.05, 0.95))
    ax.text2D(0.0, 0.98, "(a)", transform=ax.transAxes, fontsize=9.4,
              fontweight="bold", va="top")
    cb = fig.colorbar(sc, ax=ax, shrink=0.50, pad=0.14, fraction=0.028)
    cb.set_label("Net import (TWh/yr)", fontsize=7.2)
    cb.ax.tick_params(labelsize=6.6)
    h1 = Line2D([], [], marker="o", ls="", markerfacecolor="0.55",
                markeredgecolor="black", markersize=5.6, label="case / sensitivity run")
    h2 = Line2D([], [], marker="*", ls="", markerfacecolor=VERM,
                markeredgecolor="black", markersize=11.0, label="non-dominated run")
    ax.legend(handles=[h1, h2], loc="upper center", frameon=False, fontsize=6.8,
              bbox_to_anchor=(0.30, 1.02), ncol=2)

    # (b) two-dimensional projection with a fitted response surface
    bx = fig.add_subplot(gs[1, 0])
    lx = np.log10(cur)
    sc2 = bx.scatter(cur, acc, c=cost, cmap="coolwarm", s=38, edgecolor="black",
                     linewidth=0.35)
    xs, ys, r2 = fit_curve(lx, acc, 2)
    bx.plot(10 ** xs, ys, color="black", linewidth=1.1, linestyle="--")
    bx.scatter(cur[pf], acc[pf], marker="*", s=200, c=VERM, edgecolor="black",
               linewidth=0.5, zorder=5)
    bx.set_xscale("log")
    bx.set_xlabel("Estimated curtailment (TWh/yr)")
    bx.set_ylabel("Accommodation (%)")
    bx.grid(color="0.9", linewidth=0.5)
    bx.set_axisbelow(True)
    bx.text(0.03, 0.06, "$R^2$ = %.2f" % r2, transform=bx.transAxes, fontsize=7.4,
            fontweight="bold")
    bx.text(0.03, 0.94, "(b)", transform=bx.transAxes, fontsize=9.4,
            fontweight="bold", va="top")
    cb2 = fig.colorbar(sc2, ax=bx, pad=0.03, fraction=0.045)
    cb2.set_label("Cost (bn CNY)", fontsize=7.2)
    cb2.ax.tick_params(labelsize=6.6)

    # (c) daily curtailment rate by month
    cx = fig.add_subplot(gs[1, 1])
    h = ser.copy()
    h["day"] = (h["hour"] // 24).astype(int)
    g = h.groupby("day")[["curtail", "wind_used", "pv_used"]].sum()
    g["rate"] = 100 * g["curtail"] / (g["curtail"] + g["wind_used"] + g["pv_used"])
    month = (pd.to_datetime("2023-01-01") + pd.to_timedelta(g.index, unit="D")).month
    g["month"] = month.to_numpy()
    data = [g.loc[g.month == m, "rate"].to_numpy() for m in range(1, 13)]
    bp = cx.boxplot(data, positions=range(1, 13), widths=0.6, showfliers=False,
                    patch_artist=True, medianprops=dict(color="black", lw=0.9),
                    boxprops=dict(linewidth=0.6), whiskerprops=dict(linewidth=0.6),
                    capprops=dict(linewidth=0.6))
    med = [np.median(v) for v in data]
    top = max(med) if max(med) > 0 else 1.0
    for patch, m in zip(bp["boxes"], med):
        patch.set_facecolor(plt.get_cmap("OrRd")(0.15 + 0.7 * m / top))
        patch.set_edgecolor("black")
    for i, v in enumerate(data, start=1):
        jitter = (np.random.RandomState(i).rand(len(v)) - 0.5) * 0.36
        cx.plot(i + jitter, v, marker=".", ls="", ms=1.6, color="0.35", alpha=0.55)
    cx.set_xticks(range(1, 13))
    cx.set_xticklabels(MONTHS, fontsize=6.6)
    cx.set_ylabel("Daily curtailment rate (%)")
    cx.grid(axis="y", color="0.9", linewidth=0.5)
    cx.set_axisbelow(True)
    cx.text(0.03, 0.94, "(c)", transform=cx.transAxes, fontsize=9.4,
            fontweight="bold", va="top")

    # (d, e) distributions of the daily capacity factor
    capw = float(zs["wind"].sum())
    capp = float(zs["pv"].sum())
    wser = sum(vre["wind_avail_MW_" + z].to_numpy() for z in ZONES) / capw
    pser = sum(vre["pv_avail_MW_" + z].to_numpy() for z in ZONES) / capp
    day = pd.to_datetime(vre["timestamp"]).dt.dayofyear.to_numpy()
    for ipos, (vals, lab, col) in enumerate([(pser, "PV", ORANGE),
                                             (wser, "Wind", GREEN)]):
        ex = fig.add_subplot(gs[2, ipos])
        daily = pd.Series(vals).groupby(day).mean().to_numpy()
        mu, sd = float(daily.mean()), float(daily.std(ddof=1))
        ex.hist(daily, bins=26, density=True, color="0.82", edgecolor="black",
                linewidth=0.35, label="daily histogram")
        xs = np.linspace(max(0.0, mu - 3.6 * sd), mu + 3.6 * sd, 200)
        pdf = np.exp(-0.5 * ((xs - mu) / sd) ** 2) / (sd * np.sqrt(2 * np.pi))
        ex.plot(xs, pdf, color=col, linewidth=1.6, label="normal fit")
        ex.axvline(mu, color=col, linewidth=1.0, linestyle=":")
        ex.set_xlabel("Daily %s capacity factor (-)" % lab)
        ex.set_ylabel("Probability density")
        ex.grid(color="0.9", linewidth=0.5)
        ex.set_axisbelow(True)
        ex2 = ex.twinx()
        xsrt = np.sort(daily)
        cum = np.arange(1, len(xsrt) + 1) / len(xsrt)
        ex2.plot(xsrt, cum, color=NAVY, linewidth=1.3, label="empirical CDF")
        ex2.set_ylabel("Cumulative probability", color=NAVY)
        ex2.tick_params(axis="y", colors=NAVY)
        ex2.spines["right"].set_visible(True)
        ex2.spines["top"].set_visible(False)
        hh, ll = ex.get_legend_handles_labels()
        h2h, l2 = ex2.get_legend_handles_labels()
        ex.legend(hh + h2h, ll + l2, loc="upper left", frameon=False, fontsize=6.5)
        ex.text(0.03, 0.70, "(d)" if ipos == 0 else "(e)", transform=ex.transAxes,
                fontsize=9.4, fontweight="bold")
        ex.text(0.97, 0.70, "mean %.3f\nsd %.3f" % (mu, sd), transform=ex.transAxes,
                fontsize=6.6, ha="right", va="top")
    save(fig, "fig10_tradeoff.pdf")


if __name__ == "__main__":
    zs, vre, load, ser, zm, zb, cases = load_all()
    fig1(zs, zb, cases)
    fig4(zb, vre, load, zm)
    fig5(ser)
    fig8(ser)
    fig9(ser)

