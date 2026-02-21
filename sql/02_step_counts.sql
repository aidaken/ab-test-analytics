-- Distinct users per step per variant
SELECT
  variant,
  step,
  COUNT(DISTINCT user_id) AS users
FROM funnel_events
GROUP BY 1,2
ORDER BY variant, step;
