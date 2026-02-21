import sqlite3
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

DB_PATH = Path("data/ab_events.db")
OUT = Path("outputs")
OUT.mkdir(exist_ok=True)

def query(con, sql):
    return pd.read_sql_query(sql, con)

def main():
    if not DB_PATH.exists():
        raise SystemExit("Missing data/ab_events.db. Run: python run_pipeline.py")

    con = sqlite3.connect(DB_PATH)

    # Payment-add by device
    device_sql = """
    WITH verified AS (
      SELECT variant, device_type, COUNT(DISTINCT user_id) AS verified_users
      FROM funnel_events
      WHERE step = 'email_verified'
      GROUP BY 1,2
    ),
    paid AS (
      SELECT variant, device_type, COUNT(DISTINCT user_id) AS paid_users
      FROM funnel_events
      WHERE step = 'payment_method_added'
      GROUP BY 1,2
    )
    SELECT
      v.variant,
      v.device_type,
      v.verified_users,
      COALESCE(p.paid_users, 0) AS paid_users,
      1.0 * COALESCE(p.paid_users, 0) / NULLIF(v.verified_users, 0) AS payment_add_rate
    FROM verified v
    LEFT JOIN paid p USING (variant, device_type)
    ORDER BY device_type, variant;
    """
    dev = query(con, device_sql)
    dev.to_csv(OUT / "payment_add_by_device.csv", index=False)

    # Plot device chart
    pivot = dev.pivot(index="device_type", columns="variant", values="payment_add_rate")
    ax = pivot.plot(kind="bar", figsize=(8, 4.5), title="Payment-add rate by device")
    ax.set_ylabel("Rate")
    plt.tight_layout()
    plt.savefig(OUT / "payment_add_by_device.png", dpi=200)
    plt.close()

    # Payment-add by channel
    channel_sql = """
    WITH verified AS (
      SELECT variant, channel, COUNT(DISTINCT user_id) AS verified_users
      FROM funnel_events
      WHERE step = 'email_verified'
      GROUP BY 1,2
    ),
    paid AS (
      SELECT variant, channel, COUNT(DISTINCT user_id) AS paid_users
      FROM funnel_events
      WHERE step = 'payment_method_added'
      GROUP BY 1,2
    )
    SELECT
      v.variant,
      v.channel,
      v.verified_users,
      COALESCE(p.paid_users, 0) AS paid_users,
      1.0 * COALESCE(p.paid_users, 0) / NULLIF(v.verified_users, 0) AS payment_add_rate
    FROM verified v
    LEFT JOIN paid p USING (variant, channel)
    ORDER BY channel, variant;
    """
    ch = query(con, channel_sql)
    ch.to_csv(OUT / "payment_add_by_channel.csv", index=False)

    pivot2 = ch.pivot(index="channel", columns="variant", values="payment_add_rate")
    ax2 = pivot2.plot(kind="bar", figsize=(8, 4.5), title="Payment-add rate by channel")
    ax2.set_ylabel("Rate")
    plt.tight_layout()
    plt.savefig(OUT / "payment_add_by_channel.png", dpi=200)
    plt.close()

    con.close()
    print("Saved segment outputs:")
    print(f"- {OUT/'payment_add_by_device.csv'}")
    print(f"- {OUT/'payment_add_by_device.png'}")
    print(f"- {OUT/'payment_add_by_channel.csv'}")
    print(f"- {OUT/'payment_add_by_channel.png'}")

if __name__ == "__main__":
    main()
