NUMERIC_FEATURES = [
    "tenure_months", "monthly_charges", "total_charges",
    "support_tickets", "late_payments", "usage_change_pct"
]
CATEGORICAL_FEATURES = ["contract_type", "payment_method"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

def input_to_frame(payload: dict):
    import pandas as pd
    return pd.DataFrame([{k: payload[k] for k in FEATURES}])
