-- SRM check: are we close to 50/50 assignment at landing?
SELECT
  variant,
  COUNT(DISTINCT user_id) AS users
FROM funnel_events
WHERE step = 'landing_viewed'
GROUP BY 1;
