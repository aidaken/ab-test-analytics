import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

DB_PATH = Path("data/ab_events.db")
OUT = Path("outputs")
OUT.mkdir(exist_ok=True)

EXPERIMENT_ID = "payment_friction_v1"

def two_prop_ztest(x1, n1, x2, n2):
    # H0: p1 == p2
    p1 = x1 / n1
    p2 = x2 / n2
    p_pool = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
    if se == 0:
        return 0.0, 1.0
    z = (p2 - p1) / se  # variant - control
    # two-sided p-value using normal approx
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    return z, p

def diff_ci(p1, n1, p2, n2, z=1.96):
    # CI for (p2 - p1) normal approx
    se = math.sqrt((p1*(1-p1))/n1 + (p2*(1-p2))/n2)
    lo = (p2 - p1) - z * se
    hi = (p2 - p1) + z * se
    return lo, hi

def main():
    if not DB_PATH.exists():
        raise SystemExit("Missing data/ab_events.db. Run src/generate_ab_data.py first.")

    con = sqlite3.connect(DB_PATH)

    # Step counts
    step_counts = pd.read_sql_query(
        """
        SELECT variant, step, COUNT(DISTINCT user_id) AS users
        FROM funnel_events
        GROUP BY 1,2
        """,
        con,
    )

    # Pivot to make rates easy
    pivot = step_counts.pivot_table(index="variant", columns="step", values="users", fill_value=0)

    def get(v, step):
        return int(pivot.loc[v, step]) if step in pivot.columns else 0

    variants = ["control", "variant"]

    # SRM check at landing
    n_control = get("control", "landing_viewed")
    n_variant = get("variant", "landing_viewed")
    total = n_control + n_variant
    expected = total / 2
    chi2 = ((n_control - expected) ** 2) / expected + ((n_variant - expected) ** 2) / expected
    # df=1 chi-square approx p-value: p = erfc(sqrt(chi2/2))
    p_srm = math.erfc(math.sqrt(chi2 / 2))

    # Primary metric: payment-add among verified
    v_control = get("control", "email_verified")
    v_variant = get("variant", "email_verified")
    pay_control = get("control", "payment_method_added")
    pay_variant = get("variant", "payment_method_added")

    p_control = pay_control / v_control
    p_variant = pay_variant / v_variant
    abs_lift = p_variant - p_control
    rel_lift = abs_lift / p_control

    z, pval = two_prop_ztest(pay_control, v_control, pay_variant, v_variant)
    ci_lo, ci_hi = diff_ci(p_control, v_control, p_variant, v_variant)

    # Secondary: first order conversion among landing
    o_control = get("control", "first_order_completed")
    o_variant = get("variant", "first_order_completed")
    p2_control = o_control / n_control
    p2_variant = o_variant / n_variant

    # Guardrails
    started_control = get("control", "payment_started")
    started_variant = get("variant", "payment_started")
    fail_control = get("control", "payment_failed")
    fail_variant = get("variant", "payment_failed")

    fraud_control = get("control", "fraud_flagged")
    fraud_variant = get("variant", "fraud_flagged")
    cb_control = get("control", "chargeback")
    cb_variant = get("variant", "chargeback")

    summary = pd.DataFrame([
        {
            "metric": "SRM check (landing split)",
            "control": f"{n_control:,}",
            "variant": f"{n_variant:,}",
            "lift": "",
            "notes": f"chi2={chi2:.3f}, p={p_srm:.4f} (want p>0.01)",
        },
        {
            "metric": "Primary: payment-add rate (paid / verified)",
            "control": f"{p_control:.4f} ({pay_control:,}/{v_control:,})",
            "variant": f"{p_variant:.4f} ({pay_variant:,}/{v_variant:,})",
            "lift": f"{abs_lift:+.4f} ({rel_lift:+.1%})",
            "notes": f"z={z:.2f}, p={pval:.4g}, 95% CI diff [{ci_lo:.4f}, {ci_hi:.4f}]",
        },
        {
            "metric": "Secondary: first-order conversion (orders / landing)",
            "control": f"{p2_control:.4f} ({o_control:,}/{n_control:,})",
            "variant": f"{p2_variant:.4f} ({o_variant:,}/{n_variant:,})",
            "lift": f"{(p2_variant - p2_control):+.4f}",
            "notes": "",
        },
        {
            "metric": "Guardrail: payment failure rate (failed / started)",
            "control": f"{(fail_control/started_control):.4f} ({fail_control:,}/{started_control:,})",
            "variant": f"{(fail_variant/started_variant):.4f} ({fail_variant:,}/{started_variant:,})",
            "lift": f"{(fail_variant/started_variant - fail_control/started_control):+.4f}",
            "notes": "",
        },
        {
            "metric": "Guardrail: fraud flag rate (fraud / orders)",
            "control": f"{(fraud_control/max(o_control,1)):.4f} ({fraud_control:,}/{o_control:,})",
            "variant": f"{(fraud_variant/max(o_variant,1)):.4f} ({fraud_variant:,}/{o_variant:,})",
            "lift": f"{(fraud_variant/max(o_variant,1) - fraud_control/max(o_control,1)):+.4f}",
            "notes": "",
        },
        {
            "metric": "Guardrail: chargeback rate (cb / orders)",
            "control": f"{(cb_control/max(o_control,1)):.4f} ({cb_control:,}/{o_control:,})",
            "variant": f"{(cb_variant/max(o_variant,1)):.4f} ({cb_variant:,}/{o_variant:,})",
            "lift": f"{(cb_variant/max(o_variant,1) - cb_control/max(o_control,1)):+.4f}",
            "notes": "",
        },
    ])

    OUT.joinpath("step_counts_by_variant.csv").write_text(step_counts.to_csv(index=False))
    OUT.joinpath("metrics_summary.csv").write_text(summary.to_csv(index=False))

    # Plot primary metric
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.bar(["control", "variant"], [p_control, p_variant])
    ax.set_title("Primary metric: payment-add rate (verified -> payment_method_added)")
    ax.set_ylabel("Rate")
    ax.set_ylim(0, max(p_variant, p_control) * 1.25)
    plt.tight_layout()
    plt.savefig(OUT / "primary_metric_payment_add_rate.png", dpi=200)

    print(summary.to_string(index=False))
    print("\nSaved:")
    print(f"- {OUT/'step_counts_by_variant.csv'}")
    print(f"- {OUT/'metrics_summary.csv'}")
    print(f"- {OUT/'primary_metric_payment_add_rate.png'}")

    con.close()

if __name__ == "__main__":
    main()
