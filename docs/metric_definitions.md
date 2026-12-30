# Metric definitions

These are written once, in `sql/04_metrics.sql`. Every later stage uses the view `analysis.order_delivery` (one row per delivered order).

| Term | Definition | Why |
|---|---|---|
| Population | Status is `delivered` and a delivery date exists: 96,470 orders | Lateness can only be judged once an order arrives |
| Late | Delivered calendar date is after the promised date | Promised dates are stored as midnight. Comparing exact times would call a parcel that arrives at 2 pm on the promised day late |
| Days versus promise | Delivered date minus promised date. Negative means early | Whole days, consistent with the late rule |
| Promise length | Promised date minus purchase date, in days | Needed for the promised-date option |
| Seller missed handover | Carrier pickup is after the latest `shipping_limit_date` on the order | An order has one pickup time but can have several item deadlines. Using the latest gives sellers the benefit of the doubt |
| Rating | Score of the most recently answered review on the order | 547 orders have more than one review. One review per order stops them counting twice |
| Low rating | 1 or 2 stars | |
| Reviewed before delivery | Review was answered before the delivery time | See finding 1 in `data_quality.md` |

The late definition matters: 1,292 orders arrived on the promised day itself. Counting them as late raises the rate from 6.77% to 8.11%.
