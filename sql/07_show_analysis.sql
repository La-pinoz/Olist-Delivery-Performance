-- 07_show_analysis.sql: print the Stage 2 results and export the quoted figures.
\pset footer off
\echo '--- WHEN: by purchase month ---'
SELECT * FROM analysis.late_by_month ORDER BY purchase_month;
\echo '--- WHERE: by customer state (200+ orders) ---'
SELECT * FROM analysis.late_by_state WHERE orders >= 200 ORDER BY late_orders DESC;
SELECT * FROM analysis.late_by_route ORDER BY orders DESC;
\echo '--- WHY: by delivery step ---'
SELECT * FROM analysis.late_by_step ORDER BY is_late, missed_handover;
\echo '--- WHY: by promise length (days) ---'
SELECT * FROM analysis.late_by_promise ORDER BY promise_length;
\echo '--- WHY: short promises, Sao Paulo state, August 2018 ---'
SELECT * FROM analysis.short_promises WHERE customer_state = 'SP' AND purchase_month = '2018-08-01' ORDER BY short_promise;
\echo '--- RATINGS ---'
SELECT * FROM analysis.rating_by_lateness ORDER BY arrival;
\echo '--- Figures quoted in docs/findings.md ---'
SELECT * FROM analysis.stage2_figures ORDER BY figure_id;
\copy (SELECT * FROM analysis.stage2_figures ORDER BY figure_id) TO 'stage2_figures.csv' WITH (FORMAT csv, HEADER true)
