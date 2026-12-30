# Which delivery fix should Olist fund first?

A business analysis project on late deliveries at Olist, a Brazilian marketplace. It covers data checks, analysis, an options comparison, business requirements and a dashboard.

**[Read the two-page case study](docs/case_study.pdf)**

## The answer

**Pilot a warning message to customers whose orders look likely to be late.** It is a judgement, not a clear win, and it does not make any parcel arrive sooner.

- 6.8% of 96,470 delivered orders were late. They average 2.27 stars, against 4.29 for on-time orders.
- 70.1% of reviewed late orders were rated *before the parcel arrived*. Ratings given while waiting are about two stars lower than those given after delivery, even among orders that were similarly late.
- In 72.2% of late orders the seller had met the handover deadline, so stricter seller rules would fix little.
- A simple rule, "not delivered two days before the promised date", flagged orders in 2018 that turned out late 68.4% of the time.

![Late rate by month, and ratings before and after delivery](docs/images/case_study_charts.png)

| Option (Jan to Aug 2018) | Late orders avoided | Low ratings avoided: Low / Base / High | Orders affected |
|---|---|---|---|
| 1. Enforce seller handover deadlines | 207 | 28 / 83 / 166 | 4,502 |
| 2. Add 2 days to every promised date | 842 | 113 / 226 / 338 | 52,777 |
| 3. Flag at-risk orders early | 0 | 83 / 316 / 531 | 5,962 |

Low, Base and High are assumptions about how sellers and customers would react, not findings. Option 2 comes first in the Low case, or in the Base case if 4 days are added instead of 2.

## Dashboard

![Dashboard overview page](docs/images/dashboard_1.png)

All three pages: [docs/dashboard.pdf](docs/dashboard.pdf)

## What is in the project

| Document | Contents |
|---|---|
| [Case study](docs/case_study.pdf) | The whole project in two pages |
| [Findings](docs/findings.md) | Where, when and why orders are late, and the link to ratings |
| [Options](docs/options.md) | The four options, the recommendation and how sure it is |
| [Business requirements](docs/brd.md) | Scope, process maps, requirements, risks, traceability |
| [User stories](docs/user_stories.md) | Acceptance criteria, with those tested on past orders marked |
| [Excel model](model/options_model.xlsx) | Options comparison with adjustable assumptions |
| [Dashboard guide](docs/dashboard.md) | How to open the Power BI project |
| [Metric definitions](docs/metric_definitions.md), [data quality](docs/data_quality.md), [decision log](docs/decision_log.md) | How terms are defined, what the checks found, and why choices were made |

| Folder | Contents |
|---|---|
| `sql/` | PostgreSQL scripts, numbered in the order they run |
| `scripts/` | One runner per stage, pandas cross-checks, and builders for the model, maps, charts and dashboard |
| `dashboard/` | Power BI project (text files, no order data) |

## How the numbers were checked

Key figures are calculated in SQL and again in pandas, and the scripts stop if they differ. Rules were tested on later orders than those used to set them. The flag rule runs as SQL and passes its acceptance tests on past orders.

## Limits

- The findings are associations. They do not prove that lateness causes low ratings.
- The data has no carrier names, costs or lost sales, so there is no profit estimate.
- No one at Olist was interviewed. Stakeholders are assumed roles.

## Rebuild it

You need PostgreSQL 18, Python with pandas and openpyxl, and the dataset saved as `data/raw/olist.zip`. From the project folder, in PowerShell:

```
powershell -ExecutionPolicy Bypass -File scripts\run_stage1.ps1
```

Then run stages 2 to 5 the same way, in order. Each asks for your PostgreSQL password. Stage 1 creates a database called `olist_delivery` and rebuilds its `raw` and `analysis` schemas, so re-run the later stages after it.

To open the dashboard, see the [dashboard guide](docs/dashboard.md). First change `DataFolder` in `dashboard/Olist.SemanticModel/definition/expressions.tmdl` to your own `data\processed` folder.

## Data and licence

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0, non-commercial use. The raw data is not included. This is an independent project, not connected to Olist.
