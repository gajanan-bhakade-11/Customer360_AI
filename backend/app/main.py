from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.bootstrap import ensure_initial_admin
from app.core.config import get_settings
from app.db.database import Base, engine, SessionLocal
from app.db.models import Customer
from app.api.routes.routes import router
from app.api.routes.auth import router as auth_router
from app.ml.service import model_service
from pathlib import Path
import pandas as pd

settings = get_settings()
app = FastAPI(title="Customer360 AI API", version="1.0.0",
              description="Customer analytics and churn prediction portfolio API.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth_router, prefix="/api")
app.include_router(router, prefix="/api")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "customer360-api"}

static_dir = Path(__file__).resolve().parents[1] / "static"
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    model_service.load()
    # Load demo CSV into an empty database for a first-run experience.
    db = SessionLocal()
    try:
        ensure_initial_admin(
            db,
            settings.initial_admin_email,
            settings.initial_admin_password,
        )
        if db.query(Customer).count() == 0:
            csv_path = Path(settings.data_path)
            if not csv_path.is_absolute():
                csv_path = (Path(__file__).resolve().parents[1] / csv_path).resolve()
            if csv_path.exists():
                df = pd.read_csv(csv_path)
                for row in df.to_dict(orient="records"):
                    db.add(Customer(
                        customer_id=str(row["customer_id"]),
                        tenure_months=int(row["tenure_months"]),
                        monthly_charges=float(row["monthly_charges"]),
                        total_charges=float(row["total_charges"]),
                        support_tickets=int(row["support_tickets"]),
                        late_payments=int(row["late_payments"]),
                        usage_change_pct=float(row["usage_change_pct"]),
                        contract_type=str(row["contract_type"]),
                        payment_method=str(row["payment_method"]),
                        churned=int(row["churn"])
                    ))
                db.commit()
    finally:
        db.close()
