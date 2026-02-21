import json
import random
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

OUT_DATA = Path("data")
OUT_DATA.mkdir(exist_ok=True)

DB_PATH = OUT_DATA / "ab_events.db"
PARAMS_PATH = OUT_DATA / "params.json"

SEED = 42
N_USERS = 20000
DAYS = 14

# Baseline funnel (matches your earlier synthetic funnel rates)
P_LANDING_TO_SIGNUP = 0.62
P_SIGNUP_TO_VERIFIED = 0.6613
P_VERIFIED_TO_PAYMENT_CONTROL = 0.560976  # 2300/4100
P_VERIFIED_TO_PAYMENT_VARIANT = 0.68      # target uplift scenario
P_PAYMENT_TO_FIRST_ORDER = 0.6087         # 1400/2300

# Guardrails (synthetic)
P_PAYMENT_FAIL_CONTROL = 0.06
P_PAYMENT_FAIL_VARIANT = 0.065   # small risk increase
P_FRAUD_FLAG_CONTROL = 0.010
P_FRAUD_FLAG_VARIANT = 0.011
P_CHARGEBACK_CONTROL = 0.003
P_CHARGEBACK_VARIANT = 0.0032

COUNTRIES = ["US", "CA", "GB", "DE", "FR", "AU"]
DEVICES = ["mobile", "desktop"]
CHANNELS = ["organic", "paid", "referral"]

@dataclass
class Event:
    user_id: int
    event_time: str
    step: str
    variant: str
    country: str
    device_type: str
    channel: str
    experiment_id: str

def iso(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).isoformat()

def bern(p: float) -> bool:
    return random.random() < p

def main():
    random.seed(SEED)
    np.random.seed(SEED)

    experiment_id = "payment_friction_v1"

    rows = []
    start = datetime.now(tz=timezone.utc) - timedelta(days=DAYS)

    for uid in range(1, N_USERS + 1):
        variant = "control" if uid % 2 == 0 else "variant"  # deterministic 50/50 split
        country = random.choice(COUNTRIES)
        device = random.choice(DEVICES)
        channel = random.choice(CHANNELS)

        # user start time spread across 14 days
        t0 = start + timedelta(seconds=int(random.random() * DAYS * 24 * 3600))

        # 1) landing_viewed always
        rows.append(Event(uid, iso(t0), "landing_viewed", variant, country, device, channel, experiment_id))

        # 2) signup_started
        if not bern(P_LANDING_TO_SIGNUP):
            continue
        t1 = t0 + timedelta(minutes=random.randint(1, 10))
        rows.append(Event(uid, iso(t1), "signup_started", variant, country, device, channel, experiment_id))

        # 3) email_verified
        if not bern(P_SIGNUP_TO_VERIFIED):
            continue
        t2 = t1 + timedelta(minutes=random.randint(2, 30))
        rows.append(Event(uid, iso(t2), "email_verified", variant, country, device, channel, experiment_id))

        # 4) payment_started (assume everyone who verifies reaches payment prompt)
        t3 = t2 + timedelta(minutes=random.randint(1, 15))
        rows.append(Event(uid, iso(t3), "payment_started", variant, country, device, channel, experiment_id))

        # Guardrail: payment_failed can happen after starting payment
        p_fail = P_PAYMENT_FAIL_VARIANT if variant == "variant" else P_PAYMENT_FAIL_CONTROL
        failed = bern(p_fail)
        if failed:
            t_fail = t3 + timedelta(minutes=random.randint(1, 5))
            rows.append(Event(uid, iso(t_fail), "payment_failed", variant, country, device, channel, experiment_id))
            # some users retry successfully, but keep it simple: fail ends session
            continue

        # 5) payment_method_added
        p_pay = P_VERIFIED_TO_PAYMENT_VARIANT if variant == "variant" else P_VERIFIED_TO_PAYMENT_CONTROL
        if not bern(p_pay):
            continue
        t4 = t3 + timedelta(minutes=random.randint(1, 10))
        rows.append(Event(uid, iso(t4), "payment_method_added", variant, country, device, channel, experiment_id))

        # 6) first_order_completed
        if not bern(P_PAYMENT_TO_FIRST_ORDER):
            continue
        t5 = t4 + timedelta(minutes=random.randint(5, 120))
        rows.append(Event(uid, iso(t5), "first_order_completed", variant, country, device, channel, experiment_id))

        # Guardrails after purchase
        fraud_p = P_FRAUD_FLAG_VARIANT if variant == "variant" else P_FRAUD_FLAG_CONTROL
        if bern(fraud_p):
            rows.append(Event(uid, iso(t5 + timedelta(minutes=5)), "fraud_flagged", variant, country, device, channel, experiment_id))

        cb_p = P_CHARGEBACK_VARIANT if variant == "variant" else P_CHARGEBACK_CONTROL
        if bern(cb_p):
            rows.append(Event(uid, iso(t5 + timedelta(days=7)), "chargeback", variant, country, device, channel, experiment_id))

    df = pd.DataFrame([e.__dict__ for e in rows])

    # Save params
    params = {
        "seed": SEED,
        "n_users": N_USERS,
        "days": DAYS,
        "experiment_id": experiment_id,
        "rates": {
            "landing_to_signup": P_LANDING_TO_SIGNUP,
            "signup_to_verified": P_SIGNUP_TO_VERIFIED,
            "verified_to_payment_control": P_VERIFIED_TO_PAYMENT_CONTROL,
            "verified_to_payment_variant": P_VERIFIED_TO_PAYMENT_VARIANT,
            "payment_to_first_order": P_PAYMENT_TO_FIRST_ORDER,
            "payment_fail_control": P_PAYMENT_FAIL_CONTROL,
            "payment_fail_variant": P_PAYMENT_FAIL_VARIANT,
            "fraud_flag_control": P_FRAUD_FLAG_CONTROL,
            "fraud_flag_variant": P_FRAUD_FLAG_VARIANT,
            "chargeback_control": P_CHARGEBACK_CONTROL,
            "chargeback_variant": P_CHARGEBACK_VARIANT,
        },
    }
    PARAMS_PATH.write_text(json.dumps(params, indent=2))

    # Write SQLite
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = sqlite3.connect(DB_PATH)
    df.to_sql("funnel_events", con, index=False)
    con.execute("CREATE INDEX idx_step_variant ON funnel_events(step, variant);")
    con.execute("CREATE INDEX idx_user ON funnel_events(user_id);")
    con.commit()
    con.close()

    print(f"Saved SQLite DB: {DB_PATH}")
    print(f"Saved params: {PARAMS_PATH}")
    print(df.head(10).to_string(index=False))
    print(f"Total events: {len(df):,}")

if __name__ == "__main__":
    main()
