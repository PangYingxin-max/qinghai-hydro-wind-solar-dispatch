# -*- coding: utf-8 -*-
"""Statistical and trade-off figures for the Renewable Energy manuscript.

Layout follows the statistical figure style of the reference literature:
box plots of the output process, probability density and empirical CDF of the
cumulative output, and two-dimensional projections of the run population with
fitted response surfaces.  Every series comes from outputs/data_build.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dispatch_lp as d

BASE = d.BASE
DB = os.path.join(BASE, "outputs", "data_build")
FIG = os.path.join(BASE, "outputs", "latex_manuscript", "figures")
ZONES = d.ZONES

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.6,
    "axes.titlesize": 9.2,
    "axes.labelsize": 8.6,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "legend.fontsize": 7.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.7,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.03,
})

NAVY = "#003F5C"
BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERM = "#D55E00"
SKY = "#56B4E9"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def save(fig, name):
    path = os.path.join(FIG, name)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path, flush=True)


def fit(x, y, deg=2):
    c = np.polyfit(x, y, deg)
    xs = np.linspace(x.min(), x.max(), 240)
    ys = np.polyval(c, xs)
    ss = float(np.sum((y - np.polyval(c, x)) ** 2))
    st = float(np.sum((y - y.mean()) ** 2))
    return xs, ys, 1 - ss / st


def nondominated(rows):
    pts = [(r["cost_bn_CNY"], r["curtail_TWh"], -r["accommodation"]) for r in rows]
    keep = []
    for i, a in enumerate(pts):
        if not any(all(b[k] <= a[k] for k in range(3))
                   and any(b[k] < a[k] for k in range(3))
                   for j, b in enumerate(pts) if j != i):
            keep.append(i)
    return keep


def load_runs():
    cases = json.load(open(os.path.join(DB, "case_results_v2.json"), encoding="utf-8"))
    rows = []
    for k, v in cases.items():
        if not v.get("success"):
            continue
        r = dict(v)
        r["run"] = k
        rows.append(r)
    return rows


# ------------------------------------------------- Fig. 10 trade-off front
def fig10(rows):
    cost = np.array([r["cost_bn_CNY"] for r in rows])
    cur = np.array([r["curtail_TWh"] for r in rows])
    acc = np.array([100 * r["accommodation"] for r in rows])
    net = np.array([r["import_TWh"] - r["export_TWh"] for r in rows])
    imp = np.array([r["import_TWh"] for r in rows])
    sto = np.array([r["storage_through_TWh"] for r in rows])
    pf = nondominated(rows)
    pf = sorted(pf, key=lambda i: cur[i])

    fig = plt.figure(figsize=(7.4, 8.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.0],
                          hspace=0.52, wspace=0.55, left=0.09, right=0.88,
                          top=0.955, bottom=0.075)

    def tag(ax, s, x=0.03, y=0.94):
        ax.text(x, y, s, transform=ax.transAxes, fontsize=9.4,
                fontweight="bold", va="top")

    # (a) cost versus curtailment, coloured by accommodation
    ax = fig.add_subplot(gs[0, 0])
    sc = ax.scatter(cur, cost, c=acc, cmap="viridis", s=40, edgecolor="black",
                    linewidth=0.4, zorder=3)
    ax.plot(cur[pf], cost[pf], color=VERM, linewidth=1.1, linestyle="--", zorder=2)
    ax.scatter(cur[pf], cost[pf], marker="*", s=190, c=VERM, edgecolor="black",
               linewidth=0.5, zorder=4)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_yticks([10, 30, 60])
    ax.set_yticklabels(["10", "30", "60"])
    ax.set_xlabel("Estimated curtailment (TWh/yr)")
    ax.set_ylabel("Model-implied cost (bn CNY)")
    ax.grid(color="0.9", linewidth=0.5)
    ax.set_axisbelow(True)
    tag(ax, "(a)")
    cb = fig.colorbar(sc, ax=ax, pad=0.03, fraction=0.045)
    cb.set_label("Accommodation (%)", fontsize=7.2)
    cb.ax.tick_params(labelsize=6.8)

    # (b) curtailment versus accommodation with a fitted response surface
    bx = fig.add_subplot(gs[0, 1])
    lx = np.log10(cur)
    sc2 = bx.scatter(cur, acc, c=cost, cmap="coolwarm", s=40, edgecolor="black",
                     linewidth=0.4, zorder=3)
    xs, ys, r2 = fit(lx, acc, 2)
    bx.plot(10 ** xs, ys, color="black", linewidth=1.2, linestyle="--", zorder=2)
    bx.scatter(cur[pf], acc[pf], marker="*", s=170, c=VERM, edgecolor="black",
               linewidth=0.5, zorder=4)
    bx.set_xscale("log")
    bx.set_xlabel("Estimated curtailment (TWh/yr)")
    bx.set_ylabel("Accommodation (%)")
    bx.grid(color="0.9", linewidth=0.5)
    bx.set_axisbelow(True)
    bx.text(0.05, 0.08, "quadratic fit, $R^2$ = %.3f" % r2, transform=bx.transAxes,
            fontsize=7.0, fontweight="bold")
    bx.text(0.97, 0.99, "(b)", transform=bx.transAxes, fontsize=9.4,
            fontweight="bold", va="top", ha="right")
    cb2 = fig.colorbar(sc2, ax=bx, pad=0.03, fraction=0.045)
    cb2.set_label("Cost (bn CNY)", fontsize=7.2)
    cb2.ax.tick_params(labelsize=6.8)

    # (c) box plot of the run population, grouped by lever family
    cx = fig.add_subplot(gs[1, 0])
    groups = [("structural", [r for r in rows if r["run"].startswith("Case")]),
              ("transfer", [r for r in rows if "transfer" in r["run"]]),
              ("demand", [r for r in rows if r["run"].startswith("S load")]),
              ("storage", [r for r in rows if "storage" in r["run"]]),
              ("capacity", [r for r in rows if "wind cap" in r["run"]]),
              ("diagnostic", [r for r in rows if r["run"] in
                              ("Upper bound", "Flat hydro budget")])]
    data = [[100 * r["accommodation"] for r in g] for _, g in groups]
    bp = cx.boxplot(data, positions=range(1, len(data) + 1), widths=0.55,
                    showfliers=False, patch_artist=True,
                    medianprops=dict(color="black", lw=0.9),
                    boxprops=dict(linewidth=0.6), whiskerprops=dict(linewidth=0.6),
                    capprops=dict(linewidth=0.6))
    med = [np.median(v) for v in data]
    for pt, v, (lab, _) in zip(bp["boxes"], med, groups):
        pt.set_facecolor(plt.get_cmap("YlGnBu")(0.20 + 0.55 * (v - 30) / 70))
        pt.set_edgecolor("black")
    for i, v in enumerate(data, start=1):
        jitter = (np.random.RandomState(i).rand(len(v)) - 0.5) * 0.30
        cx.plot(i + jitter, v, marker="o", ls="", ms=2.4, color="0.35", alpha=0.7)
    cx.set_xticks(range(1, len(groups) + 1))
    cx.set_xticklabels([g[0] for g in groups], rotation=22, ha="right", fontsize=7.0)
    cx.set_ylabel("Accommodation (%)")
    cx.set_ylim(25, 112)
    cx.grid(axis="y", color="0.9", linewidth=0.5)
    cx.set_axisbelow(True)
    cx.text(0.03, 0.06, "dots: individual runs, $n$ = %d" % len(rows),
            transform=cx.transAxes, fontsize=6.8)
    tag(cx, "(c)", y=0.985)

    # (d) curtailment versus gross import
    dx = fig.add_subplot(gs[1, 1])
    dx.scatter(cur, imp, c=sto, cmap="cividis", s=40, edgecolor="black",
               linewidth=0.4, zorder=3)
    xs2, ys2, r22 = fit(np.log10(cur), imp, 2)
    dx.plot(10 ** xs2, ys2, color="black", linewidth=1.2, linestyle="--", zorder=2)
    dx.set_xscale("log")
    dx.set_xlabel("Estimated curtailment (TWh/yr)")
    dx.set_ylabel("Gross imports (TWh/yr)")
    dx.grid(color="0.9", linewidth=0.5)
    dx.set_axisbelow(True)
    dx.text(0.97, 0.08, "$R^2$ = %.3f" % r22, transform=dx.transAxes, fontsize=7.0,
            fontweight="bold", ha="right")
    tag(dx, "(d)")

    # (e) cost versus net import, grouped by demand scale
    ex = fig.add_subplot(gs[2, 0])
    ex.axvline(0, color="0.35", linewidth=0.8, linestyle=":")
    ex.scatter(net, cost, c=acc, cmap="plasma", s=40, edgecolor="black",
               linewidth=0.4, zorder=3)
    ex.text(0.03, 0.88, "net exporter", transform=ex.transAxes, fontsize=6.4,
            va="top", color="0.35")
    ex.text(0.97, 0.88, "net importer", transform=ex.transAxes, fontsize=6.4,
            va="top", ha="right", color="0.35")
    ex.set_xlabel("Net imports (TWh/yr)")
    ex.set_ylabel("Model-implied cost (bn CNY)")
    ex.grid(color="0.9", linewidth=0.5)
    ex.set_axisbelow(True)
    tag(ex, "(e)")

    # (f) storage throughput versus curtailment
    fx = fig.add_subplot(gs[2, 1])
    fx.scatter(cur, sto, c=acc, cmap="summer", s=40, edgecolor="black",
               linewidth=0.4, zorder=3)
    fx.set_xscale("log")
    fx.set_xlabel("Estimated curtailment (TWh/yr)")
    fx.set_ylabel("Storage throughput (TWh/yr)")
    fx.grid(color="0.9", linewidth=0.5)
    fx.set_axisbelow(True)
    tag(fx, "(f)")
    h1 = Line2D([], [], marker="o", ls="", markerfacecolor="0.6",
                markeredgecolor="black", markersize=5.4, label="case or sensitivity run")
    h2 = Line2D([], [], marker="*", ls="", markerfacecolor=VERM,
                markeredgecolor="black", markersize=10.5, label="non-dominated run")
    fig.legend(handles=[h1, h2], loc="upper center", ncol=2, frameon=False,
               fontsize=7.4, bbox_to_anchor=(0.5, 0.995))
    save(fig, "fig9_tradeoff.pdf")


# ------------------------------------------------- Fig. 11 output statistics
def box_by_hour(ax, vals, col, lab):
    data = [vals[h::24] for h in range(24)]
    bp = ax.boxplot(data, positions=range(24), widths=0.62, showfliers=False,
                    patch_artist=True, medianprops=dict(color="black", lw=0.9),
                    boxprops=dict(linewidth=0.55), whiskerprops=dict(linewidth=0.55),
                    capprops=dict(linewidth=0.55))
    med = np.array([np.median(v) for v in data])
    hi = med.max() if med.max() > 0 else 1.0
    for pt, m in zip(bp["boxes"], med):
        pt.set_facecolor(plt.get_cmap("YlGnBu")(0.25 + 0.55 * m / hi))
        pt.set_edgecolor("black")
    ax.plot(range(24), med, color=col, marker="o", ms=3.0, linewidth=1.2,
            label="hourly median")
    ticks = list(range(0, 24, 4))
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(t) for t in ticks], fontsize=7.6)
    ax.set_xlabel("Hour of day (LST)")
    ax.set_ylabel("%s power output (MW)" % lab)
    ax.grid(axis="y", color="0.9", linewidth=0.5)
    ax.set_axisbelow(True)


def density_cdf(ax, vals, col, lab, xlab):
    mu, sd = float(np.mean(vals)), float(np.std(vals, ddof=1))
    ax.hist(vals, bins=34, density=True, color="0.84", edgecolor="black",
            linewidth=0.3, label="histogram")
    xs = np.linspace(max(0.0, mu - 3.8 * sd), mu + 3.8 * sd, 240)
    ax.plot(xs, np.exp(-0.5 * ((xs - mu) / sd) ** 2) / (sd * np.sqrt(2 * np.pi)),
            color=col, linewidth=1.6, label="normal fit")
    ax.set_xlabel(xlab)
    ax.set_ylabel("Probability density")
    ax.grid(color="0.9", linewidth=0.5)
    ax.set_axisbelow(True)
    ax2 = ax.twinx()
    xsrt = np.sort(vals)
    ax2.plot(xsrt, np.arange(1, len(xsrt) + 1) / len(xsrt), color=NAVY,
             linewidth=1.3, label="empirical CDF")
    ax2.set_ylabel("Cumulative probability", color=NAVY)
    ax2.tick_params(axis="y", colors=NAVY)
    ax2.spines["right"].set_visible(True)
    ax2.spines["top"].set_visible(False)
    hh, ll = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.text(0.035, 0.90, "mean %.1f\nsd %.1f" % (mu, sd), transform=ax.transAxes,
            fontsize=6.4, ha="left", va="top")


def fig11(vre):
    pv = sum(vre["pv_avail_MW_" + z].to_numpy() for z in ZONES)
    wn = sum(vre["wind_avail_MW_" + z].to_numpy() for z in ZONES)
    day = pd.to_datetime(vre["timestamp"]).dt.dayofyear.to_numpy()
    week = ((day - 1) // 7).astype(int)
    pv_d = pd.Series(pv).groupby(day).sum().to_numpy() * 1e-3
    wn_d = pd.Series(wn).groupby(day).sum().to_numpy() * 1e-3
    pv_w = pd.Series(pv).groupby(week).sum().to_numpy() * 1e-3
    wn_w = pd.Series(wn).groupby(week).sum().to_numpy() * 1e-3

    fig = plt.figure(figsize=(7.4, 8.5))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.0],
                          hspace=0.62, wspace=0.42, left=0.10, right=0.90,
                          top=0.955, bottom=0.115)

    def tag(ax, s):
        ax.text(0.03, 0.995, s, transform=ax.transAxes, fontsize=9.4,
                fontweight="bold", va="top")

    ax = fig.add_subplot(gs[0, 0])
    box_by_hour(ax, pv, ORANGE, "PV")
    tag(ax, "(a)")

    bx = fig.add_subplot(gs[0, 1])
    box_by_hour(bx, wn, GREEN, "Wind")
    tag(bx, "(b)")

    cx = fig.add_subplot(gs[1, 0])
    density_cdf(cx, pv_d, ORANGE, "PV, daily", "Daily PV energy (GWh)")
    tag(cx, "(c)")

    dx = fig.add_subplot(gs[1, 1])
    density_cdf(dx, wn_d, GREEN, "Wind, daily", "Daily wind energy (GWh)")
    tag(dx, "(d)")

    ex = fig.add_subplot(gs[2, 0])
    density_cdf(ex, pv_w, ORANGE, "PV, weekly", "Weekly PV energy (GWh)")
    tag(ex, "(e)")

    fx = fig.add_subplot(gs[2, 1])
    density_cdf(fx, wn_w, GREEN, "Wind, weekly", "Weekly wind energy (GWh)")
    tag(fx, "(f)")
    med_h = Line2D([], [], color=ORANGE, marker="o", ms=3.4, linewidth=1.2)
    q_box = Patch(facecolor="0.80", edgecolor="black", linewidth=0.6)
    hist_h = Patch(facecolor="0.84", edgecolor="black", linewidth=0.3)
    norm_h = Line2D([], [], color=ORANGE, linewidth=1.6)
    cdf_h = Line2D([], [], color=NAVY, linewidth=1.3)
    fig.legend([q_box, med_h, hist_h, norm_h, cdf_h],
               ["interquartile box", "hourly median", "histogram",
                "normal fit", "empirical CDF"],
               loc="lower center", ncol=5, frameon=False, fontsize=7.0,
               bbox_to_anchor=(0.5, 0.005), handlelength=1.8, columnspacing=1.4)
    save(fig, "fig4_output_stats.pdf")


if __name__ == "__main__":
    rows = load_runs()
    vre = pd.read_csv(os.path.join(DB, "renewable_zone_available_MW_2023.csv"))
    fig10(rows)
    fig11(vre)
