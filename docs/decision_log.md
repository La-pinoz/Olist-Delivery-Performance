# Decision log

| # | Date | Decision | Reason |
|---|---|---|---|
| 1 | 2026-12-30 | Late is judged on calendar dates | Promised dates have no time of day. See `metric_definitions.md` |
| 2 | 2026-12-30 | Load raw tables without primary keys, then test uniqueness in SQL | Problems get counted and explained instead of stopping the load. It exposed the repeated `review_id` values |
| 3 | 2026-12-30 | One review per order: the most recently answered | Avoids double counting. Averaging the reviews instead gives the same 4.29 and 2.27 |
| 4 | 2026-12-30 | Keep rows with odd pickup times | Few rows, and deleting them would need a judgement on which timestamp is wrong |
| 5 | 2026-12-30 | Report late-order ratings split by review timing | 70.1% of those reviews came before delivery, which changes what the headline means |
| 6 | 2026-12-30 | Check headline metrics twice: SQL and pandas | Catches logic errors. The two are written separately from the same definitions, so this does not test the definitions themselves |
| 7 | 2026-12-30 | Give each quoted Stage 2 figure an ID and one saved view | Any number in the documents can be traced and recalculated |
| 8 | 2026-12-30 | Compare ratings before and after delivery within the same lateness band | Tests whether waiting customers rate lower only because their parcels were later. They do not |
| 9 | 2026-12-30 | Use only single-seller orders to rank sellers | Multi-seller orders have one pickup time, so the seller at fault is unknown |
| 10 | 2026-12-30 | Do not name a cause for the peak months | The data shows slower transit but not the reason |
| 11 | 2026-12-30 | Test options on orders purchased Jan to Aug 2018, with targets set from orders delivered before 2018 | A rule judged on the data that set it looks better than it is |
| 12 | 2026-12-30 | Compare options on low ratings avoided, not money | Costs, margins and lost sales are not in the data |
| 13 | 2026-12-30 | No weighted scoring matrix | Weights would be invented and could be tuned to any answer. Effort and risk are described in words |
| 14 | 2026-12-30 | Recommend a pilot of early flags, with a break-even | It looks best at the default inputs but rests on an untested assumption |
| 15 | 2026-12-30 | Do not carry over the brief's route-level promise rule | The brief found it did about the same as adding days to every promise, which is simpler |
| 16 | 2026-12-30 | Write the flag rule as working SQL | Acceptance criteria can be tested on past orders instead of only described |
| 17 | 2026-12-30 | Keep the first random split, although its groups differ by 2.7 points with no messages sent | 1,000 other splits show the method is fair. Picking a nicer split would be cherry-picking |
| 18 | 2026-12-30 | Expand only if the cut is at least 3.8 points and significant | Significance alone would have passed the no-message split above |
| 19 | 2026-12-30 | Keep survey timing out of the pilot | Changing it would alter ratings without changing service |
| 20 | 2026-12-30 | Save the dashboard as a Power BI project (.pbip) | The files are text, so changes can be tracked in Git. No order data is stored in them |
| 21 | 2026-12-30 | Read exported CSV files instead of connecting to PostgreSQL | No password or database driver needed. Data must be exported again after a change |
| 22 | 2026-12-30 | Hide states with fewer than 300 orders and months outside Jan 2017 to Aug 2018 in the charts | Rates from few orders jump around. The totals still include them |

## Changes from the early findings in the brief

| Figure | Brief | Now | Why |
|---|---|---|---|
| Median days early | 11 | 12 | Whole calendar days, matching the late rule. By exact time it is 11.9 days |
| On-time orders rated 1-2 stars | 9.2% | 9.3% | Uses the latest review per order. Averaging an order's reviews gives 9.2% |
