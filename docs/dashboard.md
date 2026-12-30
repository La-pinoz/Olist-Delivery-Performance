# Dashboard guide

## Open it

1. Run `scripts\run_stage5.ps1` once. It exports the data and checks it against the SQL metrics.
2. Open `dashboard\Olist.pbip` in Power BI Desktop.
3. Choose **Home > Refresh**. The first load takes up to a minute. If a yellow or red bar then asks you to apply changes, choose **Apply changes**.
4. Save with **Ctrl+S**. The data stays in a local cache that Git ignores.

If the project folder moves, choose **Transform data > Edit parameters** and update `DataFolder`.

## Pages

| Page | Question | What it shows |
|---|---|---|
| Overview | When and where are orders late? | Headline figures, late rate by month and by state |
| Why and ratings | What goes with lateness, and with low ratings? | Transit time, seller handover, ratings before and after delivery |
| Options and pilot | What should be funded first? | Estimates for three options, and how accurate the early flags were |

Year and state filters are on the first two pages. The third page is fixed to the test period, January to August 2018.

## Data model

A small star schema: `Orders` holds one row per delivered order and links to `Calendar` (by purchase date) and `State`. `Options` holds the estimates from the Excel model and is not linked. Measures are in `Orders`, each with a description.

## Points to know

- **Days in transit, late (27.9)** covers all late orders. `findings.md` quotes 31.6, which covers only late orders where the seller met the deadline.
- The state chart hides states with fewer than 300 orders *in the current filter*, so small states can disappear when a year is chosen.
- The option estimates are a copy of the Excel model's results. After changing the model, save it in Excel and run `run_stage5.ps1` again.
- `scripts/build_dashboard.py` recreates the project files and overwrites changes made in Power BI.
