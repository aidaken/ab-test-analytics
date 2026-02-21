-- Guardrails: payment failure rate + fraud/chargeback rates
WITH started AS (
  SELECT variant, COUNT(DISTINCT user_id) AS started
  FROM funnel_events
  WHERE step = 'payment_started'
  GROUP BY 1
),
failed AS (
  SELECT variant, COUNT(DISTINCT user_id) AS failed
  FROM funnel_events
  WHERE step = 'payment_failed'
  GROUP BY 1
),
orders AS (
  SELECT variant, COUNT(DISTINCT user_id) AS orders
  FROM funnel_events
  WHERE step = 'first_order_completed'
  GROUP BY 1
),
fraud AS (
  SELECT variant, COUNT(DISTINCT user_id) AS fraud
  FROM funnel_events
  WHERE step = 'fraud_flagged'
  GROUP BY 1
),
cb AS (
  SELECT variant, COUNT(DISTINCT user_id) AS chargebacks
  FROM funnel_events
  WHERE step = 'chargeback'
  GROUP BY 1
)
SELECT
  s.variant,
  s.started,
  f.failed,
  ROUND(1.0 * f.failed / NULLIF(s.started, 0), 4) AS payment_failure_rate,
  o.orders,
  COALESCE(fr.fraud, 0) AS fraud_flags,
  ROUND(1.0 * COALESCE(fr.fraud, 0) / NULLIF(o.orders, 0), 4) AS fraud_flag_rate,
  COALESCE(c.chargebacks, 0) AS chargebacks,
  ROUND(1.0 * COALESCE(c.chargebacks, 0) / NULLIF(o.orders, 0), 4) AS chargeback_rate
FROM started s
LEFT JOIN failed f USING (variant)
LEFT JOIN orders o USING (variant)
LEFT JOIN fraud fr USING (variant)
LEFT JOIN cb c USING (variant);
