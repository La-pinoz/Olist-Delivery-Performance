# Business requirements: early-flag pilot

Version 1.0, 30 December 2026. Status: student project using public Olist data. It has not been reviewed by Olist.

**How the requirements were produced:** from analysis of the dataset and published research. No one at Olist was interviewed. Stakeholders are assumed roles, and items marked *proposed* are the author's suggestions for a real team to confirm.

IDs starting with S, O or P are figures in the SQL views `stage2_figures`, `option_figures` and `pilot_figures`.

## 1. Problem

Late orders get poor ratings, and most of those ratings are given before the parcel arrives.

- From January to August 2018, 4,078 of 52,777 delivered orders were late (O02, O01).
- 2,797 late orders were reviewed before delivery, and 81.9% of those got 1-2 stars. For late orders reviewed after delivery it was 18.6% (O15 to O17).
- Of late orders surveyed before delivery, 98.5% were surveyed after the promised date had passed (P13).

The marketplace could therefore reach customers before the survey does. In an experiment with 276 participants, an email warning of possible delivery problems improved how people then described the retailer [1]. Whether that would work for Olist customers is unknown, so this is a pilot.

## 2. Goal and decision rule

**Goal:** find out whether one early message reduces 1-2 star ratings on orders likely to be late.

**Measure:** share of 1-2 star ratings among flagged, reviewed orders, contact group against no-contact group. The past level is 46.1% (P12).

| Result | Decision |
|---|---|
| Contact group is lower by 3.8 points or more, and the 95% confidence interval excludes zero | Expand |
| Anything else | Do not expand. Consider option 2, starting with a test of its effect on sales |

- **Why 3.8 points (P14):** that would match the estimated benefit of adding 2 days to every promise. The estimate rests on the Base assumptions in `model/options_model.xlsx`.
- **Why both conditions:** in a trial split of past orders, where no messages were sent, the groups still differed by 2.7 points by chance (P10, P11). Significance alone would have passed it. Repeating the split 1,000 times gave an average gap of zero, so the method is fair (`scripts/check_random_split.py`).
- **Length:** about 2,699 reviewed orders per group, or 7.4 months at 2018 volumes (P15, P16). This gives an 80% chance of detecting a true 3.8-point cut at the 5% level. Because the result must also reach 3.8 points, a true effect of exactly that size would pass only about half the time. The result should be read once, at the end.

## 3. Scope

**In:** a daily check, random grouping, one message per flagged order, result tracking, a final report.

**Out:** changing promised dates, survey timing, seller penalties, carrier management, refunds or vouchers, machine learning.

Survey timing stays out on purpose. Moving the survey would change ratings without changing service, and would hide the effect of the message.

## 4. Stakeholders (assumed roles)

| Role | Interest |
|---|---|
| Marketplace operations manager | Owns the pilot and the final decision |
| Customer support lead | Handles replies to messages |
| Data analyst | Runs the check and reports results |
| Customer | Wants to know where the order is |
| Seller | May be contacted by customers after a message |
| Privacy or legal adviser | Confirms customer data is used properly |

## 5. Process

**Current**

![Current process](images/process_current.svg)

**Proposed**

![Proposed process](images/process_proposed.svg)

## 6. Requirements

"Day D" is the promised delivery date. Priority: Must or Should. Acceptance criteria are in `user_stories.md`.

| ID | Requirement | Priority | Based on |
|---|---|---|---|
| FR1 | After the close of day D-2, the system shall flag every order that is not delivered, cancelled or unavailable | Must | O14; precision 68.4% (`option3_warning`) |
| FR2 | The system shall flag an order no more than once | Must | One message per order keeps the test clean |
| FR3 | The system shall assign each flagged order to the contact or no-contact group using a fixed rule on the order ID, before any message is sent | Must | P09 to P11 |
| FR4 | The system shall send one message to each contact-group order on day D-1, before 12:00 (*time proposed*) | Must | P13; experiment [1] |
| FR5 | The message shall say the order *may* be late, state the promised date and give a support contact. It shall not state a new delivery date | Must | 1,884 of 5,962 flagged orders arrived on time (O14, O02) |
| FR6 | The system shall not send the message if the order is delivered before sending | Must | Reduces false alarms |
| FR7 | The system shall record order ID, flag date, group, send time, delivery time, rating and review time | Must | Needed for the measure in section 2 |
| FR8 | The final report shall compare the groups as assigned, whether or not the message was delivered, with a 95% confidence interval | Must | Prevents a biased comparison |
| FR9 | The system shall report each month the share of flagged orders that arrived late, and alert the owner if it is below 50% (*level proposed*) | Should | Fell to 38.2% in August 2018 (`option_by_month`) |
| NFR1 | The daily check shall run every calendar day and finish by 06:00 (*time proposed*) | Must | 39.2% of runs with flags fall on a weekend (P08) |
| NFR2 | The system shall handle at least 200 flagged orders in one day (*margin proposed*) | Must | Median 35, highest 161 (P06, P07) |
| NFR3 | The message shall contain no personal data beyond the customer's own order details | Must | Good practice; legal review needed |

## 7. Assumptions and constraints

- Delivery status is up to date by the end of each day. If scans arrive late, false alarms rise.
- The marketplace can message customers directly. The dataset does not show whether it can.
- The dataset holds only each order's final status. The replay leaves out orders that were later cancelled, so a live run would flag somewhat more.
- 748 flagged orders from the test period have no delivery recorded (P05). A live run would include them in the workload. They cannot count towards the lateness figures.

## 8. Risks

| Risk | Response |
|---|---|
| Warning a customer whose parcel is on time lowers the rating | Cautious wording (FR5), last check before sending (FR6), monthly tracking (FR9) |
| Messages have no effect | The no-contact group shows this, and the decision rule stops the pilot |
| Messages increase support contacts | Support lead reviews volume weekly during the pilot |
| Promises get shorter and flags get less accurate | FR9 alert |
| 7 months is too long for the business | See open question 1 |

The pilot does not make any parcel arrive sooner. Most of the extra time in late orders arises after carrier pickup (S15 to S17), which is outside this scope.

## 9. Open questions

1. Is a pilot of about 7 months acceptable? A shorter one could only detect a larger effect.
2. Which channel should be used: email, SMS or app?
3. What does Brazilian data protection law require for this message and for a no-contact group?
4. Can carriers supply a status that explains the delay?

## 10. Traceability

| Goal | Finding | Requirements | User story |
|---|---|---|---|
| Find orders likely to be late | The rule flags all late orders; 68.4% of flags are late | FR1, FR2, NFR1, NFR2 | US1 |
| Reach customers before the survey | 98.5% of these surveys follow the promised date (P13) | FR4, FR5, FR6, NFR3 | US2, US3 |
| Know whether it works | Random gaps of 2.7 points can occur (P10, P11) | FR3, FR7, FR8 | US4, US5 |
| Notice if the rule weakens | 38.2% of flags were late in August 2018 | FR9 | US6 |

## 11. Research used

Read as university summaries, not the full papers.

1. [Copenhagen Business School, 2026](https://www.cbs.dk/en/latest/late-deliveries-and-unfriendly-drivers-cost-online-retailers-stars), on a study by Tobias Schäfers in the *Journal of Service Research*. The summary gives no effect size and does not say whether the 276 participants were real customers.
2. [Emory Goizueta, 2020](https://goizueta.emory.edu/node/31471), on a study by Cui, Sun, Lu and Golden. Promising delivery one day faster raised sales with no change in actual speed. This supports treating longer promises (option 2) as a sales risk.
3. [University of Iowa, 2026](https://tippie.uiowa.edu/node/12106), on a study by Nozari and Alavi in *Production and Operations Management*. Late delivery was associated with product ratings 0.4 stars lower on another platform.
