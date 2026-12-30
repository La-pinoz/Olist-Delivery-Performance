# User stories: early-flag pilot

Requirements are in `brd.md`. Roles are assumed. Day D is the promised delivery date.

The last column shows whether a criterion was tested on past orders with `scripts/run_stage4.ps1`, or needs a live system.

## US1. Daily list of at-risk orders
As an operations manager, I want a daily list of orders that may miss their promised date, so that we can act before the customer complains.

| # | Acceptance criterion | Status |
|---|---|---|
| 1 | Given an order not delivered, cancelled or unavailable at the close of day D-2, when the check runs, then the order is on the list (FR1) | Tested: all late orders in the test period were flagged (P04 = 0) |
| 2 | Given an order delivered on or before day D-2, when the check runs, then it is not on the list (FR1) | Tested: P03 = 0 |
| 3 | Given an order already flagged, when the check runs on later days, then it is not flagged again (FR2) | Tested: P02 = 0 |
| 4 | Given any calendar day, including weekends, when 06:00 arrives, then that day's check has finished (NFR1) | Needs a live system |
| 5 | Given 200 flagged orders in one day, when the check runs, then all 200 are listed by 06:00 (NFR2) | Needs a live system |

## US2. Early message
As a customer, I want to be told before the promised date if my order may be late, so that I am not left guessing.

| # | Acceptance criterion | Status |
|---|---|---|
| 1 | Given an order in the contact group and still undelivered, when it is 12:00 on day D-1, then exactly one message has been sent (FR4) | Needs a live system |
| 2 | Given any message, then it says the order "may" be late, shows the promised date and a support contact, and gives no new delivery date (FR5) | Check by review of the template |
| 3 | Given any message, then it contains only the customer's own order details (NFR3) | Check by review of the template |

Example wording (*proposed*): "Your order [number] is due by [date] and may arrive later than planned. We are following it. If you need help, contact us at [link]."

## US3. No needless warnings
As a customer support lead, I want messages stopped for orders that have just arrived, so that customers are not confused.

| # | Acceptance criterion | Status |
|---|---|---|
| 1 | Given a flagged order delivered before its message is sent, when messages go out, then none is sent for it (FR6) | Needs a live system |

## US4. Fair comparison
As a data analyst, I want flagged orders split at random, so that a difference in ratings can be put down to the message.

| # | Acceptance criterion | Status |
|---|---|---|
| 1 | Given a flagged order, when it is assigned, then the group depends only on the order ID and is the same every time (FR3) | Tested: SQL and Python give the same groups |
| 2 | Given the test-period orders, when they are split, then each group holds between 48% and 52% (FR3) | Tested: contact group is 50.1% (P09) |
| 3 | Given an order in the no-contact group, then no pilot message is sent for it (FR3) | Needs a live system |

## US5. Pilot result
As an operations manager, I want one clear result at the end, so that I can decide whether to expand.

| # | Acceptance criterion | Status |
|---|---|---|
| 1 | Given a flagged order, then all fields listed in FR7 are stored, with blanks only for events that have not happened (FR7) | Needs a live system |
| 2 | Given at least 2,699 reviewed orders per group, when the report runs, then it shows each group's 1-2 star share, the difference and its 95% confidence interval (FR8) | Needs a live system |
| 3 | Given a contact-group order whose message was not sent, when the report runs, then the order still counts in the contact group (FR8) | Needs a live system |
| 4 | Given the result, then the report states "expand" or "do not expand" using the rule in section 2 of the BRD (FR8) | Needs a live system |

## US6. Warning if the rule weakens
As a data analyst, I want to see each month how many flags were right, so that we notice if the rule stops working.

| # | Acceptance criterion | Status |
|---|---|---|
| 1 | Given a completed month, when the monthly report runs, then it shows late orders as a share of flagged, delivered orders (FR9) | Tested on past months: `option_by_month` |
| 2 | Given that share is below 50%, then the pilot owner is alerted (FR9) | Needs a live system. August 2018 (38.2%) would have triggered it |
