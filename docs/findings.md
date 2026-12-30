# Stage 2 findings: where, when and why orders are late

IDs in brackets (S01 to S30) are rows in the view `analysis.stage2_figures`. Other numbers come from the named views in `sql/06_analysis.sql`. All 30 figures were also recalculated in pandas. These are associations in past data; none of them proves a cause.

## 1. When: three months hold almost half the late orders

November 2017, February 2018 and March 2018 had 21.6% of orders but 48.3% of late orders (S01, S02). The late rate was 15.1% in those months and 4.5% in the others (S03, S04).

Average transit time was 12.4 days in those months against 8.5 in the others (S05, S06). Promises did not get longer to match. The average promise was 23.2 days in November 2017, against 23.7 in October, and it fell from 25.2 days in February 2018 to 22.7 in March (`late_by_month`).

The data does not say why transit slowed. November includes Black Friday, but no column confirms that as the reason. These three months were chosen after looking at the results, so they describe the past and are not a forecast.

## 2. Where: Rio de Janeiro stands out

Rio de Janeiro state had 12.8% of orders but 22.9% of late orders (S07, S08). Its late rate was 31.2% in the peak months and 6.6% otherwise (S09, S10). Sao Paulo state had 7.9% and 3.6% (S11, S12).

Sao Paulo still has the most late orders (1,820 against Rio's 1,495) because it has over three times as many orders. Some north-eastern states have higher rates than Rio, such as Alagoas at 21.4% and Maranhao at 17.4%, but few orders: 85 and 125 late (`late_by_state`).

Orders crossing a state border were late 8.1% of the time, against 4.5% within one state (S13, S14).

## 3. Why: mostly after the carrier collects the parcel

- In 72.2% of late orders, the seller met the handover deadline (S15).
- Among orders where the seller met the deadline, late ones spent 31.6 days in transit on average and on-time ones 8.0 (S16, S17). Some gap is expected, since a long transit is what makes an order late. The useful part is that the extra time was after pickup.
- Missed handovers vary little between states (mostly 7% to 11%), while late rates vary a lot. Seller handover does not explain the geography (`late_by_state`).

**What handover enforcement could fix.** 1,814 late orders had a missed handover (S18). Taking the seller's overrun off the delivery time would put 812 of them on time, which is 12.4% of all late orders (S19, S20). This is an estimate: it assumes every seller complies and transit time stays the same.

**Missed handovers are concentrated.** 100 of 2,948 sellers account for 53.9% of missed handovers, but also 33.2% of orders (S21 to S23). Part of the concentration is simply size. These sellers were ranked on the same data, so the figure may look weaker on later orders.

## 4. Longer promises do not line up neatly with fewer late orders

Late rates are 5.0% for promises of 8-14 days, 7.6% for 22-28 days and 3.5% for 36 days or more (`late_by_promise`). Long promises are given to harder routes, so this table cannot show what would happen if a promise changed. Stage 3 needs a before-and-after style test instead.

The exception is very short promises. Orders promised within 7 days were late 16.9% of the time. Almost all of them are Sao Paulo state orders from August 2018. In that state and month, 17.3% of the short promises were late against 5.1% of the longer ones, even though the short-promise orders spent less time in transit (2.3 days against 4.2). Those promises look too tight (`short_promises`).

## 5. Ratings: the low scores come from customers still waiting

| Arrival | Reviewed before delivery | Reviewed after delivery |
|---|---|---|
| 1-3 days late | 1.72 (416 reviews) | 3.75 (1,436) |
| 4-7 days late | 1.64 (1,352) | 3.69 (396) |
| 8+ days late | 1.65 (2,705) | 3.37 (76) |

Stage 1 asked whether the gap was only because the waiting customers had later parcels. It is not: the gap is about two stars among orders with similar lateness (S27 to S30). Customers who answer slowly may still differ from those who answer at once, so this remains an association.

**The survey timing helps explain it.** For on-time orders, 97.0% of surveys went out within a day of delivery (S24). For late orders, 74.5% went out before the parcel arrived (S25), and 87.8% of those were sent 1-3 days after the promised date (S26). It looks as if passing the promised date triggers the survey. That is inferred from the dates; Olist does not document it here.

## What this means for the options

| Option | What Stage 2 adds |
|---|---|
| 1. Enforce seller handover | Could avoid about 12% of late orders if every seller complied, so the realistic figure is lower. Stage 3 tested aiming it at the sellers with the most past misses, and that worked poorly (`options.md`) |
| 2. Change promised dates | Promises did not lengthen when transit slowed, and very short promises were often missed. Needs testing on later orders |
| 3. Flag at-risk orders early | Destination and a missed handover are both associated with lateness and known before delivery. Peak months were only identified afterwards, so a rule cannot assume them. Low ratings sit with customers still waiting, which is where early contact would act |

None of the options directly speeds up the carrier, where most of the extra time arises. The dataset has no carrier names, so that cannot be analysed further.

**A point to raise in Stage 3:** delaying the survey until delivery would probably raise the average score without improving any delivery. It should not be counted as a delivery fix.
