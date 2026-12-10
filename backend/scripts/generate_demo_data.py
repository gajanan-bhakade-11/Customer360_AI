import argparse
from pathlib import Path
import numpy as np
import pandas as pd

def generate(n=1200, seed=42):
    rng = np.random.default_rng(seed)
    tenure = rng.integers(1, 73, n)
    monthly = np.clip(rng.normal(72, 22, n), 18, 150)
    total = np.maximum(0, tenure * monthly * rng.uniform(0.75, 1.08, n))
    tickets = rng.poisson(1.2, n)
    late = rng.poisson(0.7, n)
    usage = rng.normal(0, 18, n)
    contracts = rng.choice(["month-to-month", "one-year", "two-year"], n, p=[.58, .25, .17])
    payments = rng.choice(["electronic", "bank_transfer", "credit_card"], n)
    # Synthetic label formula intentionally creates learnable patterns.
    logit = (-1.25 + 0.035 * tickets + 0.20 * late - 0.018 * tenure
             + 0.75 * (contracts == "month-to-month")
             - 0.45 * (contracts == "two-year")
             - 0.018 * usage)
    prob = 1 / (1 + np.exp(-logit))
    churn = rng.binomial(1, prob)
    return pd.DataFrame({
        "customer_id": [f"CUST-{i+1:05d}" for i in range(n)],
        "tenure_months": tenure, "monthly_charges": monthly.round(2),
        "total_charges": total.round(2), "support_tickets": tickets,
        "late_payments": late, "usage_change_pct": usage.round(2),
        "contract_type": contracts, "payment_method": payments, "churn": churn
    })

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="../data/customers.csv")
    parser.add_argument("--rows", type=int, default=1200)
    args = parser.parse_args()
    out = Path(args.output)
    if not out.is_absolute():
        out = (Path.cwd() / out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    generate(args.rows).to_csv(out, index=False)
    print(f"Wrote {args.rows} synthetic rows to {out}")
