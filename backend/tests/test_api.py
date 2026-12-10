from fastapi.testclient import TestClient
from app.main import app
from app.api.routes.auth import get_current_user
from app.db.models import User

def test_health():
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

def test_churn_input_validation():
    app.dependency_overrides[get_current_user] = lambda: User(
        id=1, email="test@example.com", password_hash="test"
    )
    try:
        with TestClient(app) as client:
            response = client.post("/api/predict/churn", json={
                "tenure_months": -2, "monthly_charges": 70, "total_charges": 500,
                "support_tickets": 1, "late_payments": 0, "usage_change_pct": 0,
                "contract_type": "month-to-month", "payment_method": "electronic"
            })
            assert response.status_code == 422
    finally:
        app.dependency_overrides.pop(get_current_user, None)

def test_value_prediction_requires_all_model_features():
    app.dependency_overrides[get_current_user] = lambda: User(
        id=1, email="test@example.com", password_hash="test"
    )
    try:
        with TestClient(app) as client:
            response = client.post("/api/predict/value", json={
                "tenure_months": 12, "monthly_charges": 70, "total_charges": 500
            })
            assert response.status_code == 422
    finally:
        app.dependency_overrides.pop(get_current_user, None)
