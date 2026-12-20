# -*- coding: utf-8 -*-
# Fig. 2: algorithm flowchart with decision diamonds, labelled Yes/No
# branches, feedback loops and a labelled diagnostic branch.
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(BASE, "outputs", "latex_manuscript", "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                    "ps.fonttype": 42})

INK = "#111111"
PROC_F, PROC_E = "#E8F0F8", "#2E5E8E"
DEC_F, DEC_E = "#FBEFD9", "#B8791A"
TERM_F, TERM_E = "#E3F1E8", "#2E7D4F"
DIAG_F, DIAG_E = "#F4EEF8", "#6B4C9A"
LOOP = "#9C2B2B"
FLOW = "#3A3A3A"

TS, LS = 6.9, 5.9
BW, BH = 30.0, 15.0


def proc(ax, cx, cy, title, lines, w=BW, h=BH, fc=PROC_F, ec=PROC_E):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=0.3",
                                linewidth=0.9, edgecolor=ec, facecolor=fc, zorder=3))
    ax.text(cx, cy + h / 2 - 2.3, title, ha="center", va="center",
            fontsize=TS, fontweight="bold", color=INK, zorder=4)
    for i, ln in enumerate(lines):
        ax.text(cx, cy + h / 2 - 6.3 - i * 2.35, ln, ha="center", va="center",
                fontsize=LS, color="#3A3A3A", zorder=4)


def term(ax, cx, cy, text, w=22.0, h=8.5):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=1.5",
                                linewidth=1.0, edgecolor=TERM_E, facecolor=TERM_F, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=TS,
            fontweight="bold", color=INK, zorder=4)


def diam(ax, cx, cy, lines, w=BW, h=18.0):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=DEC_F, edgecolor=DEC_E,
                         linewidth=0.9, zorder=3))
    for i, ln in enumerate(lines):
        ax.text(cx, cy + (len(lines) - 1) * 1.8 - i * 3.6, ln, ha="center",
                va="center", fontsize=LS, color=INK, zorder=4)


def arrow(ax, p0, p1, color=FLOW, lw=0.9, ls="-", z=2):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=8.0,
                                 linewidth=lw, color=color, linestyle=ls, zorder=z,
                                 shrinkA=0.0, shrinkB=0.0))


def build():
    fig, ax = plt.subplots(figsize=(7.2, 8.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 162)
    ax.axis("off")

    A, B, C = 20.0, 58.0, 89.0

    # ---------------- column A: reconstruction
    term(ax, A, 145.0, "Start")
    proc(ax, A, 127.0, "1  Load and match inputs",
         ["2023 reanalysis: 25 wind, 46 PV sites",
          "paired records: 6 wind, 8 PV plants",
          "node, network and hydro ledgers"])
    proc(ax, A, 108.5, "2  Fit conversion models",
         ["wind power curve, 0.5 m/s bins",
          "PV plane of array and cell temperature",
          "parameters from paired records only"])
    proc(ax, A, 90.0, "3  Quality screen",
         ["per-unit peak within [0.85, 1.05]",
          "5 of 6 wind and 6 of 8 PV accepted",
          "drop 2100 W/m2 irradiance product"])
    diam(ax, A, 70.0, ["Enough quality-confirmed", "paired samples for",
                       "every station model?"])
    proc(ax, A, 50.0, "4  Correct driver and rebuild",
         ["WS110 to 70 m, per-site shear",
          "apply both models, hour by hour",
          "aggregate sites to the eight zones"])
    proc(ax, A, 31.0, "5  Anchor zones to ledger",
         ["wind: speed offset, bisection",
          "PV: multiplicative factor",
          "criterion 10%; met below 0.1%"])
    diam(ax, A, 12.0, ["Anchored CF within", "10% of the delivered",
                       "node capacity factor?"])

    # ---------------- column B: dispatch and results
    proc(ax, B, 145.0, "6  Reconcile capacity basis",
         ["sites to 24 wind and 46 PV nodes",
          "nodes to eight administrative zones",
          "current-installed provider ledger"])
    proc(ax, B, 126.5, "7  Optimise zonal dispatch",
         ["3 reservoirs, 10 storage units",
          "11 corridors, 8 GW gateway",
          "600 MW coal block",
          "8,760 h at 2 h, transport LP"])
    diam(ax, B, 107.0, ["Energy balance closes and", "ledger residual within",
                        "tolerance?"])
    proc(ax, B, 87.0, "8  Build the case set",
         ["5 structural cases",
          "8 one-factor sensitivities",
          "2 labelled diagnostics"])
    proc(ax, B, 68.0, "9  Report and rank levers",
         ["accommodation, curtailment",
          "imports, exports, storage use",
          "network vs reservoir vs storage"])
    term(ax, B, 49.0, "End: planning insight", 26.0, 8.5)

    # ---------------- column C: feedback rules and diagnostics
    ax.add_patch(Rectangle((C - 11.0, 120.0), 22.0, 32.0, facecolor="#F8F8F5",
                           edgecolor="0.6", linewidth=0.8, zorder=1))
    ax.text(C, 149.5, "Feedback rules", ha="center", va="center", fontsize=TS,
            fontweight="bold", color="#333333", zorder=3)
    rules = [
        "(a) too few quality-",
        "confirmed paired",
        "samples: exclude the",
        "station, record the",
        "reason, reload and",
        "retry;",
        "",
        "(b) anchored CF outside",
        "10% of the delivered",
        "node CF: update the",
        "zonal scalar and re-",
        "anchor (step 5).",
    ]
    for i, ln in enumerate(rules):
        ax.text(C - 10.0, 146.0 - i * 2.2, ln, ha="left", va="center",
                fontsize=LS - 0.4, color="#333333", zorder=3)
    proc(ax, C, 101.0, "D1  Upper-bound run",
         ["unchanged network,", "unanchored series:",
          "curtailment 1.02->2.69", "TWh/yr; accommodation", "98.49% -> 96.42%"],
         w=22.0, h=17.0, fc=DIAG_F, ec=DIAG_E)
    proc(ax, C, 81.0, "D2  Flat hydro budget",
         ["17.90 TWh spread over", "the twelve months:",
          "hydro 38.47 vs 34.09", "TWh/yr; cost 5.45 vs", "7.07 bn CNY"],
         w=22.0, h=17.0, fc=DIAG_F, ec=DIAG_E)

    # ---------------- arrows
    arrow(ax, (A, 140.8), (A, 134.5))
    arrow(ax, (A, 119.5), (A, 116.0))
    arrow(ax, (A, 101.0), (A, 97.5))
    arrow(ax, (A, 82.5), (A, 79.0))
    arrow(ax, (A, 61.0), (A, 57.5))
    ax.text(A + 2.8, 64.0, "Yes", fontsize=LS, color=INK)
    arrow(ax, (A, 42.5), (A, 38.5))
    arrow(ax, (A, 23.5), (A, 21.0))

    # quality-failure feedback loop (left lane)
    ax.plot([A - BW / 2, 3.0], [70.0, 70.0], color=LOOP, lw=0.85, ls="--", zorder=2)
    ax.plot([3.0, 3.0], [70.0, 127.0], color=LOOP, lw=0.85, ls="--", zorder=2)
    arrow(ax, (3.0, 127.0), (A - BW / 2, 127.0), color=LOOP, lw=0.85, ls="--")
    ax.text(A - BW / 2 - 4.6, 73.5, "No", fontsize=LS, color=LOOP)

    # anchoring feedback loop (second left lane)
    ax.plot([A - BW / 2, 6.4], [12.0, 12.0], color=LOOP, lw=0.85, ls="--", zorder=2)
    ax.plot([6.4, 6.4], [12.0, 31.0], color=LOOP, lw=0.85, ls="--", zorder=2)
    arrow(ax, (6.4, 31.0), (A - BW / 2, 31.0), color=LOOP, lw=0.85, ls="--")
    ax.text(A - BW / 2 - 4.6, 15.5, "No", fontsize=LS, color=LOOP)

    # anchored output: bottom bus of column A up to the top bus and into column B
    ax.plot([A + BW / 2, 39.5], [12.0, 12.0], color=FLOW, lw=0.9, zorder=2)
    ax.plot([39.5, 39.5], [12.0, 156.0], color=FLOW, lw=0.9, zorder=2)
    ax.plot([39.5, B], [156.0, 156.0], color=FLOW, lw=0.9, zorder=2)
    arrow(ax, (B, 156.0), (B, 152.8), color=FLOW)
    ax.text(A + BW / 2 + 1.0, 9.4, "Yes: anchored series enters every case",
            fontsize=LS - 0.4, color="0.25", ha="left")

    arrow(ax, (B, 137.2), (B, 134.5))
    arrow(ax, (B, 119.0), (B, 116.0))
    arrow(ax, (B, 98.0), (B, 94.5))
    ax.text(B + 2.8, 101.5, "Yes", fontsize=LS, color=INK)
    arrow(ax, (B, 79.5), (B, 76.0))
    arrow(ax, (B, 60.5), (B, 53.5))

    # re-solve feedback loop (lane between columns B and C)
    ax.plot([B + BW / 2, 74.0], [107.0, 107.0], color=LOOP, lw=0.85, ls="--", zorder=2)
    ax.plot([74.0, 74.0], [107.0, 126.5], color=LOOP, lw=0.85, ls="--", zorder=2)
    arrow(ax, (74.0, 126.5), (B + BW / 2, 126.5), color=LOOP, lw=0.85, ls="--")
    ax.text(B + BW / 2 + 1.6, 110.0, "No", fontsize=LS, color=LOOP)

    # labelled diagnostic branch
    ax.plot([B + BW / 2, 77.0], [87.0, 87.0], color=FLOW, lw=0.9, zorder=2)
    ax.plot([77.0, 77.0], [87.0, 101.0], color=FLOW, lw=0.9, zorder=2)
    arrow(ax, (77.0, 101.0), (C - 11.0, 101.0), color=FLOW)
    ax.plot([77.0, 77.0], [101.0, 81.0], color=FLOW, lw=0.9, zorder=2)
    arrow(ax, (77.0, 81.0), (C - 11.0, 81.0), color=FLOW)
    ax.text(75.2, 91.0, "diagnostic runs", fontsize=LS - 0.6,
            color="#333333", ha="center", rotation=90, va="center")

    ax.text(A, 160.5, "A  reconstruction", ha="center",
            fontsize=TS, fontweight="bold", color=PROC_E)
    ax.text(B, 160.5, "B  dispatch and results", ha="center",
            fontsize=TS, fontweight="bold", color=PROC_E)
    ax.text(C, 160.5, "C  diagnostics", ha="center", fontsize=TS,
            fontweight="bold", color=DIAG_E)

    out = os.path.join(FIG, "fig2_flowchart.pdf")
    fig.savefig(out, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print("wrote", out, flush=True)


if __name__ == "__main__":
    build()
