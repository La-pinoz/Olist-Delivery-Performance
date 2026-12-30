"""Second check: recompute the headline metrics in pandas, straight from the
zipped CSVs, and compare them with the SQL results.

Usage: python crosscheck.py <olist.zip> <headline_metrics.csv>
Exits with an error if any figure differs.
"""
import sys
import zipfile

import pandas as pd

zip_path, sql_path = sys.argv[1:3]


def read(name, dates, cols):
    with zipfile.ZipFile(zip_path) as z, z.open(f"olist_{name}_dataset.csv") as f:
        return pd.read_csv(f, usecols=cols + dates, parse_dates=dates)


orders = read("orders", ["order_delivered_carrier_date", "order_delivered_customer_date",
                         "order_estimated_delivery_date"], ["order_id", "order_status"])
items = read("order_items", ["shipping_limit_date"], ["order_id"])
reviews = read("order_reviews", ["review_answer_timestamp"], ["order_id", "review_score"])

d = orders[(orders.order_status == "delivered") & orders.order_delivered_customer_date.notna()]
d = d.merge(items.groupby("order_id").shipping_limit_date.max().reset_index(), how="left", on="order_id")
last = reviews.sort_values("review_answer_timestamp").drop_duplicates("order_id", keep="last")
d = d.merge(last, how="left", on="order_id")

delivered, promised = d.order_delivered_customer_date, d.order_estimated_delivery_date
days = (delivered.dt.normalize() - promised.dt.normalize()).dt.days
late = days > 0
known = d.order_delivered_carrier_date.notna() & d.shipping_limit_date.notna()
missed = d.order_delivered_carrier_date > d.shipping_limit_date
score, has = d.review_score, d.review_score.notna()
before = d.review_answer_timestamp < delivered

pandas_values = {
    "M01": len(d),
    "M02": late.sum(),
    "M03": late.mean() * 100,
    "M04": (delivered > promised).mean() * 100,
    "M05": days.median(),
    "M06": score[~late].mean(),
    "M07": score[late].mean(),
    "M08": (score[~late & has] <= 2).mean() * 100,
    "M09": (score[late & has] <= 2).mean() * 100,
    "M10": missed[late & known].mean() * 100,
    "M11": late[known & missed].mean() * 100,
    "M12": late[known & ~missed].mean() * 100,
    "M13": before[late & has].mean() * 100,
    "M14": score[late & has & before].mean(),
    "M15": score[late & has & ~before].mean(),
}

sql = pd.read_csv(sql_path, dtype={"value": str}).set_index("metric_id")
assert set(sql.index) == set(pandas_values), "Metric lists differ"
bad = 0
for m, value in pandas_values.items():
    text = sql.value[m]
    places = len(text.split(".")[1]) if "." in text else 0
    # Allow half a unit in the last printed place (SQL values are rounded).
    ok = abs(float(text) - value) <= 0.5 * 10 ** -places + 1e-9
    bad += not ok
    print(f"{m}  SQL {text:>8}  pandas {value:12.4f}  {'match' if ok else 'MISMATCH'}")
sys.exit(f"{bad} metric(s) do not match" if bad else 0)
