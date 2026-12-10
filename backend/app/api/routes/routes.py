from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.database import get_db
from app.db.models import Customer
from app.schemas.customer import ChurnInput, CustomerOut
from app.ml.service import model_service
from app.ml.recommendations import generate_recommendations
from app.api.routes.auth import get_current_user

router = APIRouter(dependencies=[Depends(get_current_user)])

@router.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total = db.query(func.count(Customer.customer_id)).scalar() or 0
    churned = db.query(func.sum(Customer.churned)).scalar() or 0
    avg_charge = db.query(func.avg(Customer.monthly_charges)).scalar() or 0
    segments = [
        {"name": "Month-to-month", "count": db.query(func.count(Customer.customer_id)).filter(Customer.contract_type == "month-to-month").scalar() or 0},
        {"name": "One-year", "count": db.query(func.count(Customer.customer_id)).filter(Customer.contract_type == "one-year").scalar() or 0},
        {"name": "Two-year", "count": db.query(func.count(Customer.customer_id)).filter(Customer.contract_type == "two-year").scalar() or 0},
    ]
    return {"total_customers": total, "churned_customers": int(churned),
            "churn_rate": round((churned / total), 4) if total else 0,
            "average_monthly_charges": round(float(avg_charge), 2),
            "contract_distribution": segments}

@router.get("/customers", response_model=list[CustomerOut])
def customers(limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
              db: Session = Depends(get_db)):
    return db.query(Customer).order_by(Customer.customer_id).offset(offset).limit(limit).all()

@router.get("/customers/{customer_id}", response_model=CustomerOut)
def customer_detail(customer_id: str, db: Session = Depends(get_db)):
    item = db.get(Customer, customer_id)
    if not item:
        raise HTTPException(status_code=404, detail="Customer not found")
    return item

@router.post("/predict/churn")
def predict_churn(payload: ChurnInput):
    try:
        return model_service.predict_churn(payload.model_dump())
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

@router.post("/predict/segment")
def predict_segment(payload: ChurnInput):
    try:
        return model_service.predict_segment(payload.model_dump())
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

@router.post("/predict/value")
def predict_value(payload: ChurnInput):
    try:
        return model_service.predict_value(payload.model_dump())
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

@router.get("/analytics/segments")
def segment_profiles():
    profiles = model_service.metrics.get("segment_profiles")
    if not profiles:
        raise HTTPException(status_code=503, detail="Segmentation profiles are unavailable; train models first.")
    return {
        "segments": profiles,
        "source": "K-Means profiles based on tenure and historical Telco charges; not future customer value.",
    }

@router.get("/analytics/billing")
def billing_patterns(db: Session = Depends(get_db)):
    def grouped_billing(column):
        rows = (
            db.query(
                column,
                func.count(Customer.customer_id),
                func.avg(Customer.monthly_charges),
                func.avg(Customer.total_charges),
                func.sum(Customer.churned),
            )
            .group_by(column)
            .all()
        )
        return [
            {
                "name": name,
                "customer_count": int(count),
                "average_monthly_charges": round(float(monthly or 0), 2),
                "average_historical_charges": round(float(total or 0), 2),
                "observed_churn_rate": round(float(churned or 0) / count, 4) if count else 0,
            }
            for name, count, monthly, total, churned in rows
            if count
        ]

    return {
        "contract_groups": grouped_billing(Customer.contract_type),
        "payment_groups": grouped_billing(Customer.payment_method),
        "source": (
            "Subscription billing patterns calculated from monthly and historical charges. "
            "The supplied Telco dataset has no item-level purchase transactions."
        ),
    }

@router.post("/recommendations")
def ai_recommendations(db: Session = Depends(get_db)):
    total = db.query(func.count(Customer.customer_id)).scalar() or 0
    if not total:
        raise HTTPException(status_code=422, detail="No customer records are available to analyze.")

    groups = []
    for column, dimension in (
        (Customer.contract_type, "contract"),
        (Customer.payment_method, "payment_method"),
    ):
        rows = (
            db.query(column, func.count(Customer.customer_id), func.sum(Customer.churned))
            .group_by(column)
            .all()
        )
        groups.extend(
            {
                "dimension": dimension,
                "group": name,
                "customer_count": int(count),
                "observed_churn_rate": round(float(churned or 0) / count, 4) if count else 0,
            }
            for name, count, churned in rows
            if count
        )

    aggregate = {
        "customer_count": int(total),
        "overall_observed_churn_rate": round(
            float(db.query(func.sum(Customer.churned)).scalar() or 0) / total, 4
        ),
        "average_monthly_charges": round(
            float(db.query(func.avg(Customer.monthly_charges)).scalar() or 0), 2
        ),
        "billing_group_churn_rates": groups,
    }
    try:
        return generate_recommendations(aggregate)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

@router.get("/models/metrics")
def model_metrics():
    return model_service.metrics or {"status": "metrics unavailable; train models first"}

@router.post("/insights")
def business_insights(db: Session = Depends(get_db)):
    def grouped_rates(column):
        rows = (
            db.query(
                column,
                func.count(Customer.customer_id),
                func.sum(Customer.churned),
            )
            .group_by(column)
            .all()
        )
        return [
            {"name": name, "total": int(total), "churned": int(churned or 0)}
            for name, total, churned in rows
            if total
        ]

    def rate(group):
        return group["churned"] / group["total"]

    total_customers = db.query(func.count(Customer.customer_id)).scalar() or 0
    if not total_customers:
        return {
            "insights": [],
            "source": "No customer records are available to analyze.",
        }

    insights = []
    contract_rates = grouped_rates(Customer.contract_type)
    if contract_rates:
        highest = max(contract_rates, key=rate)
        lowest = min(contract_rates, key=rate)
        insights.append({
            "title": f"Highest observed churn: {highest['name']} contracts",
            "detail": (
                f"{rate(highest):.1%} ({highest['churned']} of {highest['total']} customers), "
                f"compared with {rate(lowest):.1%} for {lowest['name']} contracts."
            ),
        })

    payment_rates = grouped_rates(Customer.payment_method)
    if payment_rates:
        highest = max(payment_rates, key=rate)
        insights.append({
            "title": f"Payment group with highest observed churn: {highest['name']}",
            "detail": (
                f"{rate(highest):.1%} ({highest['churned']} of {highest['total']} customers) "
                "in this dataset. This describes an association, not a cause."
            ),
        })

    early = {
        "total": db.query(func.count(Customer.customer_id))
        .filter(Customer.tenure_months <= 12).scalar() or 0,
        "churned": db.query(func.sum(Customer.churned))
        .filter(Customer.tenure_months <= 12).scalar() or 0,
    }
    established = {
        "total": db.query(func.count(Customer.customer_id))
        .filter(Customer.tenure_months > 12).scalar() or 0,
        "churned": db.query(func.sum(Customer.churned))
        .filter(Customer.tenure_months > 12).scalar() or 0,
    }
    if early["total"] and established["total"]:
        early_rate = early["churned"] / early["total"]
        established_rate = established["churned"] / established["total"]
        insights.append({
            "title": "Compare first-year and established customers",
            "detail": (
                f"Observed churn is {early_rate:.1%} for customers with up to 12 months "
                f"of tenure and {established_rate:.1%} for customers with longer tenure."
            ),
        })

    return {
        "insights": insights,
        "source": (
            f"Descriptive comparisons calculated from {total_customers:,} customer records. "
            "Not LLM-generated, causal findings, or individual predictions."
        ),
    }
