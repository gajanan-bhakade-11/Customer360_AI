import numpy as np
from app.ml.service import ModelService


class FixedChurnModel:
    def predict_proba(self, frame):
        assert "contract_type" in frame
        return np.array([[0.7, 0.3]])


def test_value_is_risk_adjusted_annual_billings_proxy():
    service = ModelService()
    service.churn = FixedChurnModel()

    estimate = service.predict_value({
        "tenure_months": 12,
        "monthly_charges": 50,
        "total_charges": 600,
        "support_tickets": 0,
        "late_payments": 0,
        "usage_change_pct": 0,
        "contract_type": "month-to-month",
        "payment_method": "electronic",
    })

    assert estimate["annualized_billings"] == 600
    assert estimate["estimated_12_month_billings"] == 420
    assert "Not a validated lifetime-value" in estimate["definition"]
