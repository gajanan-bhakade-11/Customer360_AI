import argparse
from pathlib import Path

import pandas as pd


CONTRACT_MAP = {
    "Month-to-month": "month-to-month",
    "One year": "one-year",
    "Two year": "two-year",
}

PAYMENT_MAP = {
    "Electronic check": "electronic",
    "Mailed check": "mailed_check",
    "Bank transfer (automatic)": "bank_transfer",
    "Credit card (automatic)": "credit_card",
}


def adapt(source_path: Path, output_path: Path) -> pd.DataFrame:
    source = pd.read_csv(source_path)
    required = [
        "customerID", "tenure", "MonthlyCharges", "TotalCharges",
        "Contract", "PaymentMethod", "Churn",
    ]
    missing = sorted(set(required) - set(source.columns))
    if missing:
        raise ValueError(f"Telco CSV is missing required columns: {missing}")

    data = pd.DataFrame({
        "customer_id": source["customerID"].astype(str),
        "tenure_months": pd.to_numeric(source["tenure"], errors="raise").astype(int),
        "monthly_charges": pd.to_numeric(source["MonthlyCharges"], errors="raise").astype(float),
        "total_charges": pd.to_numeric(source["TotalCharges"], errors="coerce").fillna(0).astype(float),
        "support_tickets": 0,
        "late_payments": 0,
        "usage_change_pct": 0.0,
        "contract_type": source["Contract"].map(CONTRACT_MAP),
        "payment_method": source["PaymentMethod"].map(PAYMENT_MAP),
        "churn": source["Churn"].map({"Yes": 1, "No": 0}),
    })

    if data["contract_type"].isna().any() or data["payment_method"].isna().any():
        raise ValueError("Unrecognized contract or payment category")
    if data["churn"].isna().any():
        raise ValueError("Churn column must contain only Yes or No")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output_path, index=False)
    print(f"Wrote {len(data)} customer rows to {output_path}")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", default="../data/customers.csv")
    args = parser.parse_args()
    adapt(Path(args.source), Path(args.output).resolve())
