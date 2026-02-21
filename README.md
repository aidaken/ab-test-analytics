# Project 2: A/B Test Analysis (Payment Friction)

This project simulates an A/B test for a fintech onboarding fix: reducing payment friction.
It generates event logs, runs SQL + Python analysis, checks SRM, estimates lift, and makes a rollout decision.

Data note: the event logs are synthetic, but the analysis pipeline is the same as real production logs.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt


