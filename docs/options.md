# Stage 3: which fix should be funded first?

**Recommendation: run option 3, early flags, as a controlled pilot, and expand it only if it passes a set threshold.** This is a judgement, not a clear win. The reasons and the weak points are below.

Figures marked O01 to O18 are rows in the view `analysis.option_figures`. Estimates come from `model/options_model.xlsx`, where every assumption can be changed.

## How the options were tested

Each option was replayed on 52,777 delivered orders purchased from January to August 2018, of which 4,078 were late (O01, O02). Targets, such as which sellers to focus on, were set using only orders delivered before 2018.

A replay shows which orders a rule would have reached. It cannot show how sellers or customers would have reacted, so those parts are assumptions.

## What the data shows

**Option 1, enforce seller handover.** If every seller had met the deadline, 414 of the 4,078 late orders would have been on time (O07), or 10%. Focusing on the 100 sellers with the most missed handovers before 2018 reaches only 90 of them (O08). Past offenders were a poor guide to later delays.

**Option 2, longer promised dates.** Adding 2 days to every promise would have avoided 842 late orders, and 4 days 1,458 (O10, O11). No parcel arrives sooner. Every customer sees a later date, and the data cannot show how many sales that would lose. Adding 4 days only in states that were later than average before 2018 avoids 523 while changing 14,932 orders (O12, O13).

**Option 3, flag at-risk orders early.** The rule: two days before the promised date, flag every order not yet delivered.

- It flags 5,962 orders, 11% of the total (O14). 68.4% of them did turn out late; before 2018 the share was 69.0% (`option3_warning`).
- It catches every late order. That is by design, since a late order is always undelivered two days before its promise. The real test is the number of false alarms: 1,884.
- It weakens when promises are short. In August 2018 only 38.2% of flagged orders were late (`option_by_month`).
- It does not prevent any late order. It gives the marketplace a chance to contact the customer first. 2,797 late orders were reviewed before delivery (O15), and 81.9% of those got 1-2 stars, against 18.6% for late orders reviewed after delivery (O16, O17).

## Estimated effect on low ratings

Orders rated 1-2 stars avoided in the test period, out of 7,014 (O04):

| Option | Low | Base | High |
|---|---|---|---|
| 1. Enforce seller handover | 28 | 83 | 166 |
| 2. Add 2 days to every promise | 113 | 226 | 338 |
| 3. Early flags | 83 | 316 | 531 |

These depend on assumptions about how people react, listed with reasons on the Inputs sheet. They are not findings.

**How sure is the ranking?** Not very.

- Option 2 comes first in the Low scenario.
- Option 2 also overtakes option 3 in the Base scenario if 4 days are added instead of 2 (391 against 316).
- Option 1 comes last in all three scenarios.

## Why option 3 first

1. **It is easy to limit and reverse.** It touches 5,962 orders, against 52,777 for option 2.
2. **Its main unknown can be measured.** A pilot can contact a random half of flagged customers and compare ratings. Option 2's main unknown, lost sales, cannot be seen in this data.
3. **It acts where low ratings arise**, while customers are still waiting.

**Threshold.** Option 3 must close about 15% of the rating gap between waiting customers and those who have received their parcel to match option 2 (2 days, Base). To match option 2 at its best case it must close about 28%. Both assume 2% of false alarms lead to an extra low rating.

If the pilot falls short of 15%, stop it and look at option 2, starting with a test of how longer promises affect sales.

## Limits

- Most of the delay happens after carrier pickup, and none of these options fixes that.
- The rating gaps are associations. Customers who review while waiting may differ from those who review later, so closing the whole gap is unlikely.
- 748 orders from the test period had no final status (O18). They are left out, but a live rule would flag some of them, so the real workload would be higher.
- Costs are not in the data, so there is no profit or payback estimate.
