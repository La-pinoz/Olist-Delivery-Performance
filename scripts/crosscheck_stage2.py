"""Second check: recompute the Stage 2 figures in pandas from the zipped CSVs.

Usage: python crosscheck_stage2.py <olist.zip> <stage2_figures.csv>
Exits with an error if any figure differs.
"""
import sys
import zipfile

import pandas as pd

zip_path, sql_path = sys.argv[1:3]


def read(name, cols, dates=()):
    with zipfile.ZipFile(zip_path) as z, z.open(f"olist_{name}_dataset.csv") as f:
        return pd.read_csv(f, usecols=[*cols, *dates], parse_dates=list(dates))


def pct(mask):
    return mask.mean() * 100


o = read("orders", ["order_id", "customer_id", "order_status"],
         ["order_purchase_timestamp", "order_delivered_carrier_date",
          "order_delivered_customer_date", "order_estimated_delivery_date"])
o.columns = ["order_id", "customer_id", "status", "bought", "pickup", "arrived", "promised"]
items = read("order_items", ["order_id", "seller_id"], ["shipping_limit_date"])
items = items.merge(read("sellers", ["seller_id", "seller_state"]), on="seller_id")
reviews = read("order_reviews", ["order_id", "review_score"],
               ["review_creation_date", "review_answer_timestamp"])

per_order = items.groupby("order_id").agg(
    deadline=("shipping_limit_date", "max"), sellers=("seller_id", "nunique"),
    seller=("seller_id", "first"), states=("seller_state", "nunique"), sstate=("seller_state", "first"))
last = reviews.sort_values("review_answer_timestamp").groupby("order_id").tail(1)

d = o[(o.status == "delivered") & o.arrived.notna()]
d = d.merge(read("customers", ["customer_id", "customer_state"]), on="customer_id")
d = d.merge(per_order, on="order_id").merge(last, on="order_id", how="left")

day = pd.Timedelta(days=1)
d["gap"] = (d.arrived.dt.normalize() - d.promised) // day
late = d.gap > 0
peak = d.bought.dt.strftime("%Y-%m").isin(["2017-11", "2018-02", "2018-03"])
transit = (d.arrived - d.pickup) / day
known = d.pickup.notna()
missed = known & (d.pickup > d.deadline)
met = known & ~missed
rj, sp = d.customer_state == "RJ", d.customer_state == "SP"
one_state = d.states == 1
same = one_state & (d.sstate == d.customer_state)
diff = one_state & (d.sstate != d.customer_state)
fixed = late & missed & ((d.arrived - (d.pickup - d.deadline)).dt.normalize() <= d.promised)
pre = d.review_answer_timestamp < d.arrived
post = d.review_answer_timestamp >= d.arrived

single = d[d.sellers == 1].assign(missed=missed)
by_seller = single.groupby("seller").missed.agg(["sum", "size"]).reset_index()
top = by_seller.sort_values(["sum", "seller"], ascending=[False, True]).head(100)

s = d[["order_id", "arrived", "promised", "gap"]].merge(reviews, on="order_id")
after_arrival = (s.review_creation_date.dt.normalize() - s.arrived.dt.normalize()) // day
after_promise = (s.review_creation_date.dt.normalize() - s.promised) // day
s_late, early = s.gap > 0, after_arrival < 0

values = [
    pct(peak), pct(peak[late]), pct(late[peak]), pct(late[~peak]), transit[peak].mean(), transit[~peak].mean(),
    pct(rj), pct(rj[late]), pct(late[rj & peak]), pct(late[rj & ~peak]), pct(late[sp & peak]), pct(late[sp & ~peak]),
    pct(late[same]), pct(late[diff]),
    pct(met[late & known]), transit[~late & met].mean(), transit[late & met].mean(),
    (late & missed).sum(), fixed.sum(), fixed.sum() / late.sum() * 100,
    len(by_seller), top["sum"].sum() / by_seller["sum"].sum() * 100, top["size"].sum() / by_seller["size"].sum() * 100,
    pct(after_arrival[~s_late].isin([0, 1])), pct(early[s_late]), pct(after_promise[s_late & early].between(1, 3)),
    d.review_score[d.gap.between(4, 7) & pre].mean(), d.review_score[d.gap.between(4, 7) & post].mean(),
    d.review_score[d.gap.between(1, 3) & pre].mean(), d.review_score[d.gap.between(1, 3) & post].mean(),
]

sql = pd.read_csv(sql_path, dtype={"value": str})
assert list(sql.figure_id) == [f"S{i:02d}" for i in range(1, len(values) + 1)], "Figure lists differ"
bad = 0
for fid, text, value in zip(sql.figure_id, sql.value, values):
    places = len(text.split(".")[1]) if "." in text else 0
    ok = abs(float(text) - value) <= 0.5 * 10 ** -places + 1e-9
    bad += not ok
    print(f"{fid}  SQL {text:>8}  pandas {value:12.4f}  {'match' if ok else 'MISMATCH'}")
sys.exit(f"{bad} figure(s) do not match" if bad else 0)
