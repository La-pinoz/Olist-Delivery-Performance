"""Is the pilot's contact / no-contact split fair?

Splits the flagged orders of Jan to Aug 2018 in 1,000 different ways. No messages
were ever sent, so any gap in low ratings between the groups is pure chance.

Usage: python check_random_split.py <olist.zip>      (takes about 15 seconds)
"""
import hashlib
import sys
import zipfile

import numpy as np
import pandas as pd

with zipfile.ZipFile(sys.argv[1]) as z:
    o = pd.read_csv(z.open("olist_orders_dataset.csv"), parse_dates=[
        "order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"])
    r = pd.read_csv(z.open("olist_order_reviews_dataset.csv"), parse_dates=["review_answer_timestamp"])

r = r.sort_values("review_answer_timestamp").groupby("order_id").tail(1)
gap = (o.order_delivered_customer_date.dt.normalize() - o.order_estimated_delivery_date).dt.days
o = o[(o.order_status == "delivered") & (gap > -2)
      & o.order_purchase_timestamp.between("2018-01-01", "2018-08-31 23:59:59")].merge(r, on="order_id")
low = (o.review_score <= 2).to_numpy()


def split_gap(salt):
    """Contact minus no-contact low-rating share, in points, and its z-score."""
    contact = np.array([int(hashlib.md5((salt + i).encode()).hexdigest(), 16) % 2 == 0 for i in o.order_id])
    a, b = low[contact], low[~contact]
    d = a.mean() - b.mean()
    return 100 * d, d / np.sqrt(a.var() / len(a) + b.var() / len(b))


ours, z_ours = split_gap("")
trials = np.array([split_gap(f"s{k}") for k in range(1000)])
print(f"Our split: gap {ours:.1f} points (z = {z_ours:.2f})")
print(f"1,000 other splits: average gap {trials[:, 0].mean():.2f}, standard deviation {trials[:, 0].std():.2f}")
print(f"Gap at least as large as ours, either direction: {100 * (abs(trials[:, 0]) >= abs(ours)).mean():.1f}%")
print(f"'Significant' at 5% by chance: {100 * (abs(trials[:, 1]) > 1.96).mean():.1f}%")
print(f"Contact group 3.8+ points lower by chance: {100 * (trials[:, 0] <= -3.785).mean():.1f}%")
