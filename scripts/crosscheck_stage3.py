"""Second check: recompute the Stage 3 option figures in pandas from the zipped CSVs.

Usage: python crosscheck_stage3.py <olist.zip> <option_figures.csv>
Exits with an error if any figure differs.
"""
import sys
import zipfile
from pathlib import Path

import pandas as pd

zip_path, sql_path = sys.argv[1:3]


def read(name, cols, dates=()):
    with zipfile.ZipFile(zip_path) as z, z.open(f"olist_{name}_dataset.csv") as f:
        return pd.read_csv(f, usecols=[*cols, *dates], parse_dates=list(dates))


raw = read("orders", ["order_id", "customer_id", "order_status"],
           ["order_purchase_timestamp", "order_delivered_carrier_date",
            "order_delivered_customer_date", "order_estimated_delivery_date"])
raw.columns = ["order_id", "customer_id", "status", "bought", "pickup", "arrived", "promised"]
items = read("order_items", ["order_id", "seller_id"], ["shipping_limit_date"])
per_order = items.groupby("order_id").agg(
    deadline=("shipping_limit_date", "max"), sellers=("seller_id", "nunique"), seller=("seller_id", "first"))
last = read("order_reviews", ["order_id", "review_score"], ["review_answer_timestamp"])
last = last.sort_values("review_answer_timestamp").groupby("order_id").tail(1)

d = raw[(raw.status == "delivered") & raw.arrived.notna()]
d = d.merge(read("customers", ["customer_id", "customer_state"]), on="customer_id")
d = d.merge(per_order, on="order_id").merge(last, on="order_id", how="left")
d["gap"] = (d.arrived.dt.normalize() - d.promised) // pd.Timedelta(days=1)
d["late"] = d.gap > 0
d["missed"] = d.pickup > d.deadline
d["fix"] = d.late & d.missed & ((d.arrived - (d.pickup - d.deadline)).dt.normalize() <= d.promised)

known = d[d.arrived < "2018-01-01"]
misses = known[known.sellers == 1].groupby("seller").missed.sum().reset_index()
top = set(misses.sort_values(["missed", "seller"], ascending=[False, True]).seller.head(100))
state_rate = known.groupby("customer_state").late.mean()
late_states = set(state_rate[state_rate > known.late.mean()].index)

in_test = raw.bought.between("2018-01-01", "2018-08-31 23:59:59")
t = d[d.bought.between("2018-01-01", "2018-08-31 23:59:59")]
low, has = t.review_score <= 2, t.review_score.notna()
in_top = (t.sellers == 1) & t.seller.isin(top)
in_state = t.customer_state.isin(late_states)
pre = t.review_answer_timestamp < t.arrived


def low_pct(mask):
    return low[mask & has].mean() * 100


values = [
    len(t), t.late.sum(), has.sum(), low.sum(), low_pct(t.late), low_pct(~t.late),
    t.fix.sum(), (t.fix & in_top).sum(), t.missed.sum(),
    t.gap.between(1, 2).sum(), t.gap.between(1, 4).sum(), (t.gap.between(1, 4) & in_state).sum(), in_state.sum(),
    (t.gap > -2).sum(), (t.late & pre).sum(), low_pct(t.late & pre), low_pct(t.late & ~pre),
    (in_test & ~raw.status.isin(["delivered", "canceled", "unavailable"])).sum(),
]

print("States later than average before 2018:", ", ".join(sorted(late_states)))
sql = pd.read_csv(sql_path, dtype={"value": str})
assert list(sql.figure_id) == [f"O{i:02d}" for i in range(1, len(values) + 1)], "Figure lists differ"
bad = 0
for fid, text, value in zip(sql.figure_id, sql.value, values):
    places = len(text.split(".")[1]) if "." in text else 0
    ok = abs(float(text) - value) <= 0.5 * 10 ** -places + 1e-9
    bad += not ok
    print(f"{fid}  SQL {text:>8}  pandas {value:12.4f}  {'match' if ok else 'MISMATCH'}")

# The two lookup tables used by the Excel model, saved next to the figures file.
folder = Path(sql_path).parent
for file, column, calc in [("option2_days.csv", "avoided_all", lambda n: t.gap.between(1, n).sum()),
                           ("option3_warning.csv", "flagged", lambda k: (t.gap > -k).sum())]:
    table = pd.read_csv(folder / file)
    ok = len(table) == 8 and all(calc(n) == v for n, v in zip(table.iloc[:, 0], table[column]))
    bad += not ok
    print(f"{file}: {'all 8 rows match' if ok else 'MISMATCH'}")
sys.exit(f"{bad} figure(s) do not match" if bad else 0)
