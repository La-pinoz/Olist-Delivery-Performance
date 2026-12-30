"""Second check: recompute the pilot figures in pandas from the zipped CSVs.

Usage: python crosscheck_stage4.py <olist.zip> <pilot_figures.csv>
Exits with an error if any figure differs or an acceptance test fails.
"""
import hashlib
import math
import sys
import zipfile

import pandas as pd

zip_path, sql_path = sys.argv[1:3]


def read(name, cols, dates):
    with zipfile.ZipFile(zip_path) as z, z.open(f"olist_{name}_dataset.csv") as f:
        return pd.read_csv(f, usecols=cols + dates, parse_dates=dates)


o = read("orders", ["order_id", "order_status"], ["order_purchase_timestamp", "order_delivered_customer_date",
                                                  "order_estimated_delivery_date"])
o.columns = ["order_id", "status", "bought", "arrived", "promised"]
reviews = read("order_reviews", ["order_id", "review_score"], ["review_creation_date", "review_answer_timestamp"])
last = reviews.sort_values("review_answer_timestamp").groupby("order_id").tail(1)[["order_id", "review_score"]]
day = pd.Timedelta(days=1)

ok_row = o.status.eq("delivered") & o.arrived.notna()
gap = (o.arrived.dt.normalize() - o.promised) // day
o["late"] = ok_row & (gap > 0)
o["run"] = o.promised - 2 * day
test = o.bought.between("2018-01-01", "2018-08-31 23:59:59")

live = ~o.status.isin(["canceled", "unavailable"]) & ~(o.status.eq("delivered") & o.arrived.isna())
undelivered = o.arrived.isna() | (o.arrived.dt.normalize() > o.run)
f = o[test & live & undelivered & (o.bought.dt.normalize() <= o.run)].copy()
f["contact"] = [int(hashlib.md5(x.encode()).hexdigest(), 16) % 2 == 0 for x in f.order_id]
r = f[f.arrived.notna()].merge(last, on="order_id")
r["low"] = r.review_score <= 2
daily = f.groupby("run").size()

s = o[ok_row].merge(reviews, on="order_id")
sent = s.review_creation_date.dt.normalize()
early = s[s.late & (sent < s.arrived.dt.normalize())]

t = o[test & ok_row].merge(last, on="order_id", how="left")
low = t[t.review_score.notna()].groupby("late").review_score.apply(lambda x: (x <= 2).mean())
two_days = (gap[test & ok_row].between(1, 2)).sum()
p1 = r.low.mean()
cut = two_days * (round(low[True], 3) - round(low[False], 3)) * 0.5 / f.arrived.notna().sum()
p2 = p1 - cut
need = math.ceil((1.96 + 0.8416) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / cut ** 2)

values = [
    f.arrived.notna().sum(), f.order_id.duplicated().sum(), (f.arrived.dt.normalize() <= f.run).sum(),
    (~o[test & o.late].order_id.isin(f.order_id)).sum(), f.arrived.isna().sum(),
    daily.median(), daily.max(), (daily.index.dayofweek >= 5).mean() * 100, f.contact.mean() * 100,
    r.low[r.contact].mean() * 100, r.low[~r.contact].mean() * 100, p1 * 100,
    (early.review_creation_date.dt.normalize() > early.promised).mean() * 100,
    cut * 100, need, 2 * need / (len(r) / 8),
]

sql = pd.read_csv(sql_path, dtype={"value": str})
assert list(sql.figure_id) == [f"P{i:02d}" for i in range(1, len(values) + 1)], "Figure lists differ"
bad = 0
for fid, text, value in zip(sql.figure_id, sql.value, values):
    places = len(text.split(".")[1]) if "." in text else 0
    ok = abs(float(text) - value) <= 0.5 * 10 ** -places + 1e-9
    bad += not ok
    print(f"{fid}  SQL {text:>8}  pandas {value:12.4f}  {'match' if ok else 'MISMATCH'}")
tests = sql.set_index("figure_id").value.astype(float)
assert tests["P01"] == 5962 and (tests[["P02", "P03", "P04"]] == 0).all(), "An acceptance test failed"
print("Acceptance tests P01 to P04 pass")
sys.exit(f"{bad} figure(s) do not match" if bad else 0)
