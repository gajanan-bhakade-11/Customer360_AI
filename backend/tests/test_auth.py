import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.auth import hash_password
from app.core.bootstrap import ensure_initial_admin
from app.db.database import Base, get_db
from app.db.models import Customer, User
from app.main import app


@pytest.fixture
def client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'auth-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with test_session() as db:
        db.add(User(email="admin@example.com", password_hash=hash_password("correct horse battery")))
        db.add_all([
            Customer(
                customer_id="C1", tenure_months=2, monthly_charges=50, total_charges=100,
                contract_type="month-to-month", payment_method="electronic", churned=1,
            ),
            Customer(
                customer_id="C2", tenure_months=30, monthly_charges=50, total_charges=1500,
                contract_type="month-to-month", payment_method="electronic", churned=0,
            ),
            Customer(
                customer_id="C3", tenure_months=5, monthly_charges=50, total_charges=250,
                contract_type="one-year", payment_method="bank_transfer", churned=0,
            ),
            Customer(
                customer_id="C4", tenure_months=40, monthly_charges=50, total_charges=2000,
                contract_type="one-year", payment_method="bank_transfer", churned=0,
            ),
        ])
        db.commit()
    try:
        with TestClient(app) as test_client:
            test_client.app.state.test_session = test_session
            yield test_client
    finally:
        app.dependency_overrides.clear()
        if hasattr(app.state, "test_session"):
            del app.state.test_session
        engine.dispose()


def test_customer_data_requires_admin_login(client):
    assert client.get("/api/health").status_code == 200
    response = client.get("/api/customers")
    assert response.status_code == 401


def test_login_sets_http_only_cookie_and_logout_revokes_session(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "ADMIN@example.com", "password": "correct horse battery"},
    )
    assert response.status_code == 200
    assert "httponly" in response.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").json() == {"email": "admin@example.com"}
    assert client.get("/api/customers").status_code == 200

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/customers").status_code == 401


def test_invalid_credentials_do_not_create_a_session(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "wrong password"},
    )
    assert response.status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/register", json={}).status_code == 404


def test_insights_use_observed_customer_records(client):
    login_response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "correct horse battery"},
    )
    assert login_response.status_code == 200

    response = client.post("/api/insights")
    assert response.status_code == 200
    result = response.json()
    assert len(result["insights"]) == 3
    assert result["insights"][0]["title"] == "Highest observed churn: month-to-month contracts"
    assert "50.0%" in result["insights"][0]["detail"]
    assert "4 customer records" in result["source"]
    assert "Not LLM-generated" in result["source"]


def test_initial_admin_bootstrap_creates_account_once(client):
    with client.app.state.test_session() as db:
        ensure_initial_admin(
            db,
            "Demo.Admin@example.com",
            "a-long-demo-password",
        )
        user = db.query(User).filter(User.email == "demo.admin@example.com").first()
        assert user is not None
        original_hash = user.password_hash

        ensure_initial_admin(db, "demo.admin@example.com", "different-password")
        db.refresh(user)
        assert user.password_hash == original_hash

    response = client.post(
        "/api/auth/login",
        json={"email": "demo.admin@example.com", "password": "a-long-demo-password"},
    )
    assert response.status_code == 200
