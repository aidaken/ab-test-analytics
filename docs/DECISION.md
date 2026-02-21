# Decision: Ship or not?

## Decision
Ship behind a staged rollout.

## Why
- SRM check passed (assignment looks healthy).
- Primary metric improved materially (+10.04pp payment-add).
- Secondary metric improved (+2.71pp first-order conversion, +271 orders per 10k).
- Only notable risk signal is payment failure rate (+1.02pp).

## Rollout plan
1) 10% traffic for 24 hours
   - verify event tracking, dashboards, SRM check
2) 50% for 2-3 days
   - watch payment failures by error_category, device_type, country
3) 100% rollout if guardrails stay within threshold

## Monitoring (daily)
Primary:
- payment-add rate (email_verified -> payment_method_added)

Secondary:
- first-order conversion (landing -> first_order_completed)
- time-to-first-order (if available)

Guardrails:
- payment failure rate (failed / started)
- fraud flags rate (fraud / orders)
- chargeback rate (chargebacks / orders)
- support tickets tagged payment (if available)

## Next iteration ideas
- improve retry flow (preserve form, clearer error copy)
- reduce payment failures (network timeouts, validation, bank declines)
- segment uplift: prioritize fixes where lift is highest (mobile vs desktop, paid vs organic)
