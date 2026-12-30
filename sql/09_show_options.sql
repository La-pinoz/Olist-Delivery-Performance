-- 09_show_options.sql: print the Stage 3 results and export the figures.
\pset footer off
\echo '--- Option 2: longer promises ---'
SELECT * FROM analysis.option2_days ORDER BY days_added;
\echo '--- Option 3: flag undelivered orders before the promised date ---'
SELECT * FROM analysis.option3_warning ORDER BY days_before_promise;
\echo '--- All options by month ---'
SELECT * FROM analysis.option_by_month ORDER BY purchase_month;
\echo '--- Figures used in the workbook ---'
SELECT * FROM analysis.option_figures ORDER BY figure_id;
\copy (SELECT * FROM analysis.option_figures ORDER BY figure_id) TO 'option_figures.csv' WITH (FORMAT csv, HEADER true)
\copy (SELECT days_added, avoided_all FROM analysis.option2_days ORDER BY 1) TO 'option2_days.csv' WITH (FORMAT csv, HEADER true)
\copy (SELECT days_before_promise, flagged FROM analysis.option3_warning ORDER BY 1) TO 'option3_warning.csv' WITH (FORMAT csv, HEADER true)
