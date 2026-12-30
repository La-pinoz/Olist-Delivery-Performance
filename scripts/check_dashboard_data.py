"""Export the option scenarios from the Excel model for Power BI, then check the
dashboard data against the SQL metrics.

Usage: python check_dashboard_data.py <data/processed folder> <options_model.xlsx>
"""
import csv
import sys
from pathlib import Path

import openpyxl
import pandas as pd

folder, model = Path(sys.argv[1]), sys.argv[2]

sheet = openpyxl.load_workbook(model, data_only=True)["Scenarios"]
rows = [[c.value for c in r] for r in sheet["A5:D7"]]
if any(v is None for r in rows for v in r):
    sys.exit("The Excel model has no calculated values. Open it in Excel, save it, and run this again.")
with open(folder / "dash_options.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["option", "low", "base", "high"])
    w.writerows([name, *(round(v, 3) for v in values)] for name, *values in rows)

d = pd.read_csv(folder / "dash_orders.csv")
known = lambda f: pd.read_csv(folder / f).set_index(pd.read_csv(folder / f).columns[0])["value"]
m, s, o = known("headline_metrics.csv"), known("stage2_figures.csv"), known("option_figures.csv")
late = d.is_late == 1
test = d.purchase_date.between("2018-01-01", "2018-08-31")
checks = [
    ("Orders", len(d), m["M01"]),
    ("Late orders", late.sum(), m["M02"]),
    ("Rating, on time", round(d.review_score[~late].mean(), 2), m["M06"]),
    ("Rating, late", round(d.review_score[late].mean(), 2), m["M07"]),
    ("Transit days, late, handover met", round(d.days_in_transit[late & (d.handover == "Met")].mean(), 1), s["S17"]),
    ("Flagged orders, Jan to Aug 2018", d.is_flagged[test].sum(), o["O14"]),
]
bad = [c for c in checks if abs(c[1] - c[2]) > 1e-9]
for name, got, want in checks:
    print(f"{name}: dashboard {got}, SQL {want}")
sys.exit("Dashboard data does not match SQL" if bad else 0)
