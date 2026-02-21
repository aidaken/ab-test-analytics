# Metrics definitions

## Primary metric
Payment-add rate (among verified)
- numerator: distinct users with payment_method_added
- denominator: distinct users with email_verified

## Secondary metrics
- First-order conversion (from landing)
  - numerator: distinct users with first_order_completed
  - denominator: distinct users with landing_viewed

## Guardrails
- Payment failure rate
  - payment_failed / payment_started
- Fraud flag rate
  - fraud_flagged / first_order_completed
- Chargeback rate
  - chargeback / first_order_completed

## Data quality checks
- SRM check at landing_viewed (expect ~50/50)
- event ordering sanity:
  landing_viewed -> signup_started -> email_verified -> payment_started -> (payment_failed OR payment_method_added) -> first_order_completed
