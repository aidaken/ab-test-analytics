-- Primary metric: payment-add rate = payment_method_added / email_verified
WITH verified AS (
  SELECT variant, COUNT(DISTINCT user_id) AS verified_users
  FROM funnel_events
  WHERE step = 'email_verified'
  GROUP BY 1
),
paid AS (
  SELECT variant, COUNT(DISTINCT user_id) AS paid_users
  FROM funnel_events
  WHERE step = 'payment_method_added'
  GROUP BY 1
)
SELECT
  v.variant,
  v.verified_users,
  p.paid_users,
  ROUND(1.0 * p.paid_users / NULLIF(v.verified_users, 0), 4) AS payment_add_rate
FROM verified v
JOIN paid p USING (variant);
