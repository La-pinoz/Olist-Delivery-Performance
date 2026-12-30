-- 05_show_results.sql: print the Stage 1 results and export the metrics.
\pset footer off
\echo '--- Data checks (0 = clean; see docs/data_quality.md) ---'
SELECT * FROM analysis.data_checks ORDER BY left(check_id, 1), substr(check_id, 2)::int;
\echo '--- Headline metrics ---'
SELECT * FROM analysis.headline_metrics ORDER BY metric_id;
\copy (SELECT * FROM analysis.headline_metrics ORDER BY metric_id) TO 'headline_metrics.csv' WITH (FORMAT csv, HEADER true)
