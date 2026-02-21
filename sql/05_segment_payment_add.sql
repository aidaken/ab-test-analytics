-- Payment-add rate segmented by device_type and channel
WITH verified AS (
  SELECT variant, device_type, channel, COUNT(DISTINCT user_id) AS verified_users
  FROM funnel_events
  WHERE step = 'email_verified'
  GROUP BY 1,2,3
),
paid AS (
  SELECT variant, device_type, channel, COUNT(DISTINCT user_id) AS paid_users
  FROM funnel_events
  WHERE step = 'payment_method_added'
  GROUP BY 1,2,3
)
SELECT
  v.variant,
  v.device_type,
  v.channel,
  v.verified_users,
  COALESCE(p.paid_users, 0) AS paid_users,
  ROUND(1.0 * COALESCE(p.paid_users, 0) / NULLIF(v.verified_users, 0), 4) AS payment_add_rate
FROM verified v
LEFT JOIN paid p USING (variant, device_type, channel)
ORDER BY payment_add_rate ASC;
