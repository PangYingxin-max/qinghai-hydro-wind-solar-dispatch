# -*- coding: utf-8 -*-
"""Regenerate every manuscript figure in the order used in the paper."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

STEPS = [
    "extract_figure_data.py",
    "make_flowchart2.py",
    "make_rich_figures.py",
    "make_stats_figures.py",
    "make_figures.py",
]

for s in STEPS:
    print("=== %s" % s, flush=True)
    subprocess.check_call([PY, os.path.join(HERE, s)], cwd=os.path.dirname(HERE))
