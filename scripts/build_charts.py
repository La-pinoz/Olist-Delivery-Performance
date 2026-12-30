"""Draw the case-study charts and save the dashboard pages as images.

Usage: python build_charts.py <dash_orders.csv> <docs folder>
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BLUE, ORANGE, GREY, INK, MUTED = "#257DE0", "#F47230", "#C9CED6", "#191919", "#666666"
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "text.color": INK, "axes.edgecolor": "#CCCCCC",
                     "xtick.color": MUTED, "ytick.color": MUTED})
d = pd.read_csv(sys.argv[1])
docs = Path(sys.argv[2])
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.75), gridspec_kw={"width_ratios": [1.25, 1]})

d["month"] = d.purchase_date.str[:7]
m = d[d.month.between("2017-01", "2018-08")].groupby("month").is_late.mean() * 100
peak = m.index.isin(["2017-11", "2018-02", "2018-03"])
a.bar(range(len(m)), m, width=0.72, color=[BLUE if p else GREY for p in peak])
for i, (v, p) in enumerate(zip(m, peak)):
    if p:
        a.text(i - (0.55 if m.index[i] == "2018-02" else 0), v + 0.4, f"{v:.1f}%", ha="center", fontsize=8.5)
ticks = [i for i, x in enumerate(m.index) if x[5:] in ("01", "04", "07", "10")]
a.set_xticks(ticks, [pd.Timestamp(m.index[i]).strftime("%b\n%Y") for i in ticks])
a.set_title("Late rate by purchase month", loc="left", fontsize=10, fontweight="bold")
a.set_ylim(0, 22)

bands = ["1-3 days late", "4-7 days late", "8+ days late"]
r = d[d.arrival.isin(bands)].pivot_table(index="arrival", columns="review_timing", values="review_score").loc[bands]
for k, (col, c, label) in enumerate([("Before delivery", ORANGE, "Reviewed before delivery"), ("After delivery", BLUE, "Reviewed after delivery")]):
    x = [i + (k - 0.5) * 0.4 for i in range(3)]
    b.bar(x, r[col], width=0.37, color=c, label=label)
    for xi, v in zip(x, r[col]):
        b.text(xi, v + 0.07, f"{v:.2f}", ha="center", fontsize=8.5)
b.set_xticks(range(3), bands)
b.set_ylim(0, 5.4)
b.legend(frameon=False, fontsize=8, loc="upper left", ncols=2, columnspacing=0.8, handlelength=1, borderaxespad=0)
b.set_title("Average rating of late orders (1-5)", loc="left", fontsize=10, fontweight="bold")
for ax in (a, b):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(length=0)
fig.tight_layout(w_pad=2)
fig.savefig(docs / "images" / "case_study_charts.png", dpi=220)

pdf = docs / "dashboard.pdf"
if pdf.exists():
    try:
        import fitz
    except ImportError:
        sys.exit("PyMuPDF is not installed, so the dashboard images were not updated")
    for i, page in enumerate(fitz.open(pdf), start=1):
        w, h = page.rect.width, page.rect.height
        page.get_pixmap(dpi=130, clip=fitz.Rect(w * .031, h * .031, w * .968, h * .969)).save(docs / "images" / f"dashboard_{i}.png")
print("Images saved")
