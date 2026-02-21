# Project 2: A/B Test Analysis (Payment Friction)

This project simulates an A/B test for a fintech onboarding fix: reducing payment friction.
It generates synthetic event logs, stores them in SQLite, runs SQL + Python analysis, checks SRM, estimates lift + confidence, and makes a rollout decision.

Data note: the event logs are synthetic, but the analysis pipeline is the same as real production logs.

## TL;DR (results)

- SRM check: **PASS** (10,000 control / 10,000 variant)
- Primary metric (payment-add rate among verified):  
  **0.5380 -> 0.6384** = **+10.04pp** (**+18.7% relative**)  
  95% CI for absolute diff: **[+7.93pp, +12.15pp]**
- Secondary metric (first-order conversion from landing):  
  **0.1352 -> 0.1623** = **+2.71pp** (**+271 first orders per 10,000 visitors**)
- Guardrail: payment failure rate worsened:  
  **0.0584 -> 0.0686** = **+1.02pp** (monitor + investigate)

Therefore, we should ship behind a ramp (10% -> 50% -> 100%) while monitoring payment failures and debugging error categories.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python run_pipeline.py
python src/segment_breakdown.py

SQL (optional)

After running the pipeline, the SQLite DB exists at data/ab_events.db:

sqlite3 -header data/ab_events.db < sql/01_srm_check.sql
sqlite3 -header data/ab_events.db < sql/03_primary_metric.sql
sqlite3 -header data/ab_events.db < sql/04_guardrails.sql
sqlite3 -header data/ab_events.db < sql/05_segment_payment_add.sql
Outputs
outputs/metrics_summary.csv (headline metrics)
outputs/primary_metric_payment_add_rate.png (chart)
outputs/step_counts_by_variant.csv (step counts)
outputs/payment_add_by_device.csv + outputs/payment_add_by_device.png
outputs/payment_add_by_channel.csv + outputs/payment_add_by_channel.png

Docs (read these if you're a recruiter)
docs/EXEC_SUMMARY.md
docs/DECISION.md
docs/METRICS.md
