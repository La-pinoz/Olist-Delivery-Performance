-- 11_show_flag_rule.sql: print one example run, the tests and the pilot figures.
\pset footer off
\echo '--- Example: first rows of the run for 5 March 2018 ---'
SELECT order_id, promised_date, pilot_group FROM analysis.flag_orders('2018-03-05') ORDER BY order_id LIMIT 5;
\echo '--- Tests and pilot figures ---'
SELECT * FROM analysis.pilot_figures ORDER BY figure_id;
\copy (SELECT * FROM analysis.pilot_figures ORDER BY figure_id) TO 'pilot_figures.csv' WITH (FORMAT csv, HEADER true)
