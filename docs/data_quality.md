# Data quality

Source: `sql/03_data_checks.sql`, saved in the table `analysis.data_checks`. There are 30 checks; 17 are clean and 13 found something.

## Clean

All nine files loaded in full. Order, customer, item, seller and product keys are unique. Every order has a customer, every item has an order and a seller, and every review has an order. No delivery comes before its purchase, every order has a promised date, and every review score is between 1 and 5.

## Found, and what we do

| Check | Found | Treatment |
|---|---|---|
| B6 Repeated `review_id` | 814 | Same review linked to several orders. Kept: we count by order |
| B7 Orders with more than one review | 547 | Use the most recently answered review |
| C5 Orders with no items | 775 | No effect: none are delivered orders (C6 = 0) |
| C7 Delivered orders with no review | 646 | Left out of rating figures only |
| D1 Delivered, but no delivery date | 8 | Excluded: lateness unknown |
| D2 Delivery date, but status not delivered | 6 | Excluded: all are cancelled orders |
| D3 No carrier pickup date | 1 | Handover is "unknown"; left out of handover figures only |
| D7 Carrier pickup before purchase | 166 | Kept. Impossible order of events, so some pickup times are wrong. 0.2% of orders |
| D8 Carrier pickup before payment approval | 1,359 | Kept. We do not use approval time |
| D9 Delivered before carrier pickup | 23 | Kept. Too few to matter |
| D10 Handover deadline after the promised date | 128 items | Kept. Sellers could meet the deadline and still be late |
| D11 Purchases outside Jan 2017 to Aug 2018 | 349 orders | Kept in totals. Leave out of monthly trends: too few orders per month |
| E4 Orders with more than one seller | 1,278 | Kept. One pickup time per order, so a missed handover cannot be pinned on one seller |

## Findings that affect the analysis

**1. Most late-order reviews were written before the parcel arrived.** Of the late orders with a review, 70.1% were reviewed before delivery. Those average 1.65 stars. Late orders reviewed after delivery average 3.72, against 4.29 for orders that arrived on time.

So the headline "late orders average 2.27" largely reflects customers who were still waiting when asked. It does not show that lateness lowers the rating of a received parcel by two stars. The two groups may also differ in other ways, such as how late they were, so the gap between 1.65 and 3.72 is an association.

**2. The end months are thin.** The data has no orders from November 2016, one from December 2016, and only 20 from September and October 2018, none of them delivered.

**3. Only delivered orders can be judged.** The other 2,971 orders are cancelled, unfinished or missing a delivery date. Some may be lost or badly delayed parcels, so 6.77% may understate the problem.
