# -*- coding: utf-8 -*-
"""Build the six vector figures of the manuscript from the reconstructed data."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, "outputs", "data_build")
FIG = os.path.join(BASE, "outputs", "latex_manuscript", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.2,
    "axes.titlesize": 9.8,
    "axes.labelsize": 9.2,
    "xtick.labelsize": 8.8,
    "ytick.labelsize": 8.8,
    "legend.fontsize": 8.4,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.7,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
})

BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERMILLION = "#D55E00"
PURPLE = "#CC79A7"
SKY = "#56B4E9"
GREY = "#5A5A5A"

ZONES = ["西宁", "海东", "黄化", "海北", "海南", "海西", "果洛", "玉树"]
EN = {
    "西宁": "Xining", "海东": "Haidong", "黄化": "Huanghua", "海北": "Haibei",
    "海南": "Hainan", "海西": "Haixi", "果洛": "Guoluo", "玉树": "Yushu",
}


def save(fig, name):
    path = os.path.join(FIG, name)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path, flush=True)


def fig1(zs):
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.3),
                                 gridspec_kw={"width_ratios": [1.0, 1.25]})
    zs = zs.copy()
    zs["re_share"] = 100 * (zs["wind"] + zs["pv"]) / (zs["wind"] + zs["pv"]).sum()
    zs["dem_share"] = 100 * zs["load_twh"] / zs["load_twh"].sum()
    zs = zs.sort_values("dem_share")
    y = np.arange(len(zs))
    h = 0.38
    ax.barh(y + h / 2, zs["re_share"], height=h, color=ORANGE,
            edgecolor="white", linewidth=0.4, label="Wind + PV capacity")
    ax.barh(y - h / 2, zs["dem_share"], height=h, color=BLUE,
            edgecolor="white", linewidth=0.4, label="Electricity demand")
    ax.set_yticks(y)
    ax.set_yticklabels([EN[z] for z in zs["zone"]])
    ax.set_xlabel("Share of provincial total (%)")
    ax.set_xlim(0, 72)
    ax.grid(axis="x", color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=False)
    ax.text(0.01, 1.02, "(a)", transform=ax.transAxes, fontsize=9.5, fontweight="bold")
    for yi, v in zip(y + h / 2, zs["re_share"]):
        if v > 5:
            ax.text(v + 1.0, yi, f"{v:.1f}", va="center", fontsize=7.6)
    for yi, v in zip(y - h / 2, zs["dem_share"]):
        if v > 5:
            ax.text(v + 1.0, yi, f"{v:.1f}", va="center", fontsize=7.6)

    pos = {
        "西宁": (101.78, 36.62), "海东": (102.55, 36.55), "黄化": (102.00, 35.90),
        "海北": (100.90, 36.95), "海南": (100.62, 36.28), "海西": (97.37, 37.37),
        "果洛": (100.24, 34.48), "玉树": (97.01, 33.00),
    }
    arcs = [
        ("西宁", "海西", 8358), ("西宁", "海东", 3095), ("西宁", "海南", 11453),
        ("西宁", "海北", 1200), ("海东", "黄化", 1500), ("西宁", "黄化", 800),
        ("海南", "果洛", 10370), ("果洛", "玉树", 6191), ("海西", "果洛", 6191),
        ("海南", "黄化", 600), ("海西", "海北", 500),
    ]
    for z1, z2, cap in arcs:
        x1, y1 = pos[z1]
        x2, y2 = pos[z2]
        bx.plot([x1, x2], [y1, y2], color=GREY, linewidth=0.5 + cap / 4000.0,
                alpha=0.55, zorder=1, solid_capstyle="round")
    cap_re = {r.zone: r.wind + r.pv for r in zs.itertuples()}
    sizes = [6 + 30 * np.sqrt(cap_re[z] / 1000.0) for z in ZONES]
    bx.scatter([pos[z][0] for z in ZONES], [pos[z][1] for z in ZONES],
               s=sizes, color=ORANGE, edgecolor="black", linewidth=0.6, zorder=3)
    offsets = {
        "西宁": (0.0, 0.16, "center", "bottom"), "海东": (0.30, 0.02, "left", "center"),
        "黄化": (0.0, -0.16, "center", "top"), "海北": (0.0, 0.16, "center", "bottom"),
        "海南": (0.0, -0.16, "center", "top"), "海西": (0.0, 0.16, "center", "bottom"),
        "果洛": (0.0, -0.16, "center", "top"), "玉树": (0.0, -0.16, "center", "top"),
    }
    for z in ZONES:
        dx, dy, ha, va = offsets[z]
        bx.text(pos[z][0] + dx, pos[z][1] + dy, EN[z], fontsize=7.6, zorder=4,
                ha=ha, va=va)
    bx.set_xlim(95.7, 103.7)
    bx.set_ylim(32.2, 38.4)
    bx.set_aspect(1.0 / np.cos(np.deg2rad(36.0)))
    bx.set_xlabel("Longitude (deg E)")
    bx.set_ylabel("Latitude (deg N)")
    bx.set_xticks([96, 98, 100, 102])
    bx.set_yticks([33, 35, 37])
    bx.grid(color="0.9", linewidth=0.5)
    bx.text(0.01, 1.02, "(b)", transform=bx.transAxes, fontsize=9.5, fontweight="bold")
    save(fig, "fig1_study_area.pdf")


def fig2():
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def box(x, y, w, h, text, fc, ec, fs=8.0, weight="normal"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec,
                               linewidth=0.9, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, zorder=3, fontweight=weight, linespacing=1.35)

    inputs = [
        (0.795, "2023 reanalysis\n25 wind + 46 PV sites"),
        (0.605, "Paired power data\n6 wind + 8 PV sites\n(5 + 6 pass QA)"),
        (0.415, "Dispatch ledger\n24 wind, 46 PV nodes"),
        (0.225, "Network ledger\n330 and 750 kV"),
    ]
    for y, label in inputs:
        box(0.005, y, 0.255, 0.150, label, "#F2F6FA", "#4D6A87")

    box(0.325, 0.720, 0.315, 0.215,
        "A. Available-power\nreconstruction\nshear, POA, CF anchor",
        "#E8F3EC", GREEN)
    box(0.325, 0.445, 0.315, 0.205,
        "B. Capacity\nreconciliation\nthree ledgers",
        "#FDF0DF", ORANGE)
    box(0.325, 0.135, 0.315, 0.220,
        "C. Zonal dispatch\n3 reservoirs, 4 storage\n11 corridors, 8 GW",
        "#E9F0FA", BLUE)

    box(0.745, 0.735, 0.250, 0.140,
        "Available power\nconsistent with ledger\n67.12 TWh/yr",
        "#FFFFFF", GREEN, fs=8.0)
    box(0.745, 0.545, 0.250, 0.140,
        "Available-power\nupper bound\n75.20 TWh/yr",
        "#FFFFFF", GREY, fs=8.0)
    box(0.745, 0.315, 0.250, 0.175,
        "Five cases\nnine sensitivities",
        "#FFFFFF", BLUE, fs=8.0)
    box(0.745, 0.120, 0.250, 0.140,
        "Labelled\nplanning insight",
        "#FFFFFF", PURPLE, fs=8.0)

    targets = [(0.322, 0.800), (0.322, 0.775), (0.322, 0.545), (0.322, 0.245)]
    for (y, _), (xt, yt) in zip(inputs, targets):
        ax.add_patch(FancyArrowPatch((0.262, y + 0.075), (xt, yt),
                                     arrowstyle="-|>", mutation_scale=8,
                                     color="0.35", linewidth=0.8,
                                     connectionstyle="arc3,rad=0.0", zorder=1))
    ax.add_patch(FancyArrowPatch((0.482, 0.720), (0.482, 0.653),
                                 arrowstyle="-|>", mutation_scale=8,
                                 color="0.35", linewidth=0.8))
    ax.add_patch(FancyArrowPatch((0.482, 0.445), (0.482, 0.358),
                                 arrowstyle="-|>", mutation_scale=8,
                                 color="0.35", linewidth=0.8))
    ax.plot([0.640, 0.690], [0.245, 0.245], color="0.35", linewidth=0.8)
    ax.plot([0.690, 0.690], [0.190, 0.805], color="0.35", linewidth=0.8)
    for y in (0.805, 0.615, 0.405, 0.190):
        ax.add_patch(FancyArrowPatch((0.690, y), (0.742, y),
                                     arrowstyle="-|>", mutation_scale=8,
                                     color="0.35", linewidth=0.8))
    ax.text(0.132, 0.975, "Inputs", ha="center", fontsize=8.4, fontweight="bold")
    ax.text(0.482, 0.975, "Methodological steps", ha="center", fontsize=8.4, fontweight="bold")
    ax.text(0.870, 0.975, "Outputs", ha="center", fontsize=8.4, fontweight="bold")
    save(fig, "fig2_framework.pdf")


def fig3(wv, pv):
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.1))
    x = np.arange(len(wv))
    w = 0.36
    ax.bar(x - w / 2, wv["ratio_110"], width=w, color=SKY, edgecolor="white",
           linewidth=0.4, label="curve applied at 110 m")
    ax.bar(x + w / 2, wv["ratio_70"], width=w, color=BLUE, edgecolor="white",
           linewidth=0.4, hatch="////", label="shear-corrected to 70 m")
    ax.axhline(1.0, color="black", linewidth=1.0, linestyle="--")
    ax.set_xticks(x)
    ax.set_xticklabels([EN[z] for z in wv["zone"]], rotation=35, ha="right")
    ax.set_ylabel("Reconstructed / delivered CF")
    ax.set_ylim(0.6, 1.85)
    ax.grid(axis="y", color="0.88", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", frameon=False, fontsize=7.8)
    ax.text(0.01, 1.02, "(a) Wind", transform=ax.transAxes, fontsize=9.5, fontweight="bold")
    ax.annotate("+55%", xy=(x[3] - w / 2, wv["ratio_110"].iloc[3]),
                xytext=(x[3] + 0.34, 1.50), fontsize=7.6, ha="left")

    xp = np.arange(len(pv))
    ax2 = bx
    target = [pv["target_cf"][z] for z in ZONES]
    raw = [pv["raw_cf"][z] for z in ZONES]
    ax2.bar(xp - w / 2, target, width=w, color=BLUE, edgecolor="white",
            linewidth=0.4, label="delivered node series")
    ax2.bar(xp + w / 2, raw, width=w, color=ORANGE, edgecolor="white",
            linewidth=0.4, label="raw POA reconstruction")
    ax2.set_xticks(xp)
    ax2.set_xticklabels([EN[z] for z in ZONES], rotation=35, ha="right")
    ax2.set_ylabel("PV capacity factor")
    ax2.set_ylim(0.0, 0.26)
    ax2.grid(axis="y", color="0.88", linewidth=0.5)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper left", frameon=False)
    ax2.text(0.01, 1.02, "(b) Photovoltaic", transform=ax2.transAxes,
             fontsize=9.5, fontweight="bold")
    save(fig, "fig3_cf_validation.pdf")


def fig4(load, vre):
    months = pd.to_datetime(load["timestamp"]).dt.month
    demand = load[[c for c in load.columns if c.startswith("load_")]].sum(axis=1) / 1e6
    wind = vre[[c for c in vre.columns if c.startswith("wind_")]].sum(axis=1) / 1e6
    pv = vre[[c for c in vre.columns if c.startswith("pv_")]].sum(axis=1) / 1e6
    d = pd.DataFrame({"m": months, "demand": demand, "wind": wind, "pv": pv})
    g = d.groupby("m").sum()
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    x = g.index.to_numpy()
    ax.plot(x, g["demand"], marker="o", ms=4, color=BLUE, linewidth=1.6, label="Demand")
    ax.plot(x, g["wind"], marker="s", ms=3.6, color=GREEN, linewidth=1.6,
            label="Wind available")
    ax.plot(x, g["pv"], marker="^", ms=3.8, color=ORANGE, linewidth=1.6,
            label="PV available")
    ax.set_xticks(x)
    ax.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                        "Sep", "Oct", "Nov", "Dec"])
    ax.set_ylabel("Monthly energy (TWh)")
    ax.set_xlim(0.6, 12.4)
    ax.set_ylim(0, 10.5)
    ax.grid(axis="y", color="0.88", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", ncol=3, frameon=False)
    ax.annotate("demand peak (Dec)", xy=(12, g["demand"].iloc[11]),
                xytext=(8.2, 6.8), fontsize=7.6,
                arrowprops=dict(arrowstyle="-", color="0.4", lw=0.6))
    ax.annotate("PV peak (Mar)", xy=(3, g["pv"].iloc[2]),
                xytext=(1.4, 5.4), fontsize=7.6,
                arrowprops=dict(arrowstyle="-", color="0.4", lw=0.6))
    save(fig, "fig4_seasonal.pdf")


def fig5(cases):
    names = ["Case 0 independent", "Case 1 copper plate", "Case 2 base",
             "Case 3 no reservoir regulation", "Case 4 double storage"]
    labels = ["C0 independent", "C1 copper plate", "C2 base",
              "C3 no regulation", "C4 double storage"]
    acc = [100 * cases[n]["accommodation"] for n in names]
    cur = [cases[n]["curtail_TWh"] for n in names]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 2.9),
                                 gridspec_kw={"width_ratios": [1.0, 1.0]})
    y = np.arange(len(names))[::-1]
    ax.hlines(y, 0, acc, color="0.8", linewidth=1.0)
    ax.scatter(acc, y, s=48, color=BLUE, zorder=3, edgecolor="black", linewidth=0.5)
    for yi, v in zip(y, acc):
        if v > 50:
            ax.text(v - 4.0, yi, f"{v:.1f}", va="center", ha="right", fontsize=7.4)
        else:
            ax.text(v + 4.0, yi, f"{v:.1f}", va="center", ha="left", fontsize=7.4)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 112)
    ax.set_xlabel("Renewable accommodation (%)")
    ax.grid(axis="x", color="0.88", linewidth=0.5)
    ax.set_axisbelow(True)
    ax.text(0.01, 1.02, "(a)", transform=ax.transAxes, fontsize=9.5, fontweight="bold")

    bx.set_xscale("log")
    bx.hlines(y, 0.1, cur, color="0.8", linewidth=1.0)
    bx.scatter(cur, y, s=48, color=VERMILLION, zorder=3, edgecolor="black", linewidth=0.5)
    for yi, v in zip(y, cur):
        txt = f"{v:.2f}" if v < 10 else f"{v:.1f}"
        if v > 10:
            bx.text(v * 0.72, yi, txt, va="center", ha="right", fontsize=7.4)
        elif v < 0.6:
            bx.text(v * 0.70, yi, txt, va="center", ha="right", fontsize=7.4)
        else:
            bx.text(v * 1.30, yi, txt, va="center", ha="left", fontsize=7.4)
    bx.set_yticks(y)
    bx.set_yticklabels([])
    bx.set_xlim(0.1, 120)
    bx.set_xlabel("Estimated curtailment (TWh/yr, log scale)")
    bx.grid(axis="x", color="0.88", linewidth=0.5, which="major")
    bx.set_axisbelow(True)
    bx.text(0.01, 1.02, "(b)", transform=bx.transAxes, fontsize=9.5, fontweight="bold")
    save(fig, "fig8_cases.pdf")


def fig6(cases):
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.4))
    (a, b), (c, d) = axes
    cap = [40, 60, 80, 100]
    tr = ["S transfer 40%", "Case 2 base", "S transfer 80%", "S transfer 100%"]
    cur = [cases[n]["curtail_TWh"] for n in tr]
    acc = [100 * cases[n]["accommodation"] for n in tr]
    a.semilogy(cap, cur, marker="o", ms=5, color=VERMILLION, linewidth=1.6)
    a.set_xticks(cap)
    a.set_ylim(0.008, 8.0)
    a.set_ylabel("Curtailment (TWh/yr)")
    a.set_xlabel("Transfer capacity (% of 35 \u00b0C rating)")
    a.grid(color="0.88", linewidth=0.5, which="both")
    a.set_axisbelow(True)
    for xi, v in zip(cap, cur):
        off = (6, -12) if v > 2 else (6, 6)
        a.annotate(f"{v:.2f}", (xi, v), textcoords="offset points", xytext=off,
                   ha="left", va="top" if v > 2 else "bottom", fontsize=7.6)
    a.text(0.02, 0.965, "(a)", transform=a.transAxes, fontsize=9.5, fontweight="bold")

    b.plot(cap, acc, marker="s", ms=5, color=BLUE, linewidth=1.6)
    b.set_xticks(cap)
    b.set_ylim(94.0, 100.6)
    b.set_ylabel("Accommodation (%)")
    b.set_xlabel("Transfer capacity (% of 35 \u00b0C rating)")
    b.grid(color="0.88", linewidth=0.5)
    b.set_axisbelow(True)
    for xi, v in zip(cap, acc):
        off = (8, 10) if v < 96 else (0, 7)
        ha = "left" if v < 96 else "center"
        b.annotate(f"{v:.2f}", (xi, v), textcoords="offset points", xytext=off,
                   ha=ha, fontsize=7.6)
    b.text(0.03, 0.90, "(b)", transform=b.transAxes, fontsize=9.5, fontweight="bold")

    ls = [0.6216, 0.70, 0.80]
    ln = ["Case 2 base", "S load 0.70", "S load 0.80"]
    imp = [cases[n]["import_TWh"] for n in ln]
    acc2 = [100 * cases[n]["accommodation"] for n in ln]
    c.plot(ls, imp, marker="o", ms=5, color=ORANGE, linewidth=1.6)
    c.set_ylim(0.0, 27.0)
    c.set_xticks(ls)
    c.set_xticklabels(["0.62", "0.70", "0.80"])
    c.set_xlabel("Demand scale s relative to the delivered series")
    c.set_ylabel("Gross imports (TWh/yr)")
    c.grid(color="0.88", linewidth=0.5)
    c.set_axisbelow(True)
    for xi, v in zip(ls, imp):
        off = (6, 6)
        c.annotate(f"{v:.1f}", (xi, v), textcoords="offset points", xytext=off,
                   ha="left", va="bottom", fontsize=7.6)
    c.text(0.02, 0.90, "(c)", transform=c.transAxes, fontsize=9.5, fontweight="bold")

    d.plot(ls, acc2, marker="s", ms=5, color=BLUE, linewidth=1.6)
    d.set_xticks(ls)
    d.set_xticklabels(["0.62", "0.70", "0.80"])
    d.set_ylim(98.15, 100.15)
    d.set_xlabel("Demand scale s relative to the delivered series")
    d.set_ylabel("Accommodation (%)")
    d.grid(color="0.88", linewidth=0.5)
    d.set_axisbelow(True)
    for xi, v in zip(ls, acc2):
        off = (8, 4) if v < 98.8 else (6, 6)
        d.annotate(f"{v:.2f}", (xi, v), textcoords="offset points", xytext=off,
                   ha="left", va="bottom", fontsize=7.6)
    d.text(0.02, 0.90, "(d)", transform=d.transAxes, fontsize=9.5, fontweight="bold")
    fig.tight_layout(h_pad=1.2, w_pad=1.6)
    save(fig, "fig11_sensitivity.pdf")


def main():
    zs = pd.read_csv(os.path.join(DB, "zone_summary_for_paper.csv"))
    wv = pd.read_csv(os.path.join(DB, "wind_cf_validation.csv"))
    pv = json.load(open(os.path.join(DB, "pv_cf_validation.json"), encoding="utf-8"))
    cases = json.load(open(os.path.join(DB, "case_results_v2.json"), encoding="utf-8"))
    fig3(wv, pv)
    fig5(cases)
    fig6(cases)


if __name__ == "__main__":
    main()
