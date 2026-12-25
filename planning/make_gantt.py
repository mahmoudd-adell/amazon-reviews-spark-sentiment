"""Redraw the Gantt chart with real calendar dates.

    python planning/make_gantt.py --start YYYY-MM-DD

Use the date the team actually started. Day numbers come from Gantt_Schedule.csv;
edit that file first if the work took longer than five days.
"""
import argparse
import csv
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--start", type=date.fromisoformat, help="leave out to show Day 1, Day 2, ...")
start = p.parse_args().start
tasks = list(csv.DictReader(open(HERE / "Gantt_Schedule.csv", encoding="utf-8")))
last = max(int(t["End day"]) for t in tasks)
fig, ax = plt.subplots(figsize=(10, 4.9))
for i, t in enumerate(tasks):
    a, b = int(t["Start day"]), int(t["End day"])
    ax.barh(i, b - a + 1, left=a - 1, height=0.58, color="#527C9F")
ax.set_yticks(range(len(tasks)), [t["Task"] for t in tasks])
ax.set_xticks([d + 0.5 for d in range(last)], [(start + timedelta(d)).strftime("%d %b %Y") if start else f"Day {d + 1}" for d in range(last)],
              rotation=30 if last > 7 else 0, fontsize=9)
ax.set_xlim(0, last)
ax.invert_yaxis()
ax.xaxis.tick_top()
ax.grid(axis="x", alpha=0.25)
ax.set_axisbelow(True)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
fig.tight_layout()
for out in (HERE / "Gantt_Chart.png", HERE.parent / "paper" / "figures" / "gantt.png"):
    fig.savefig(out, dpi=200)
print("Saved Gantt chart", f"starting {start}" if start else "with relative days")
