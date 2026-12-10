import re
from pydantic import BaseModel, Field, ConfigDict, field_validator

class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    customer_id: str
    tenure_months: int
    monthly_charges: float
    total_charges: float
    support_tickets: int
    late_payments: int
    usage_change_pct: float
    contract_type: str
    payment_method: str
    churned: int

class ChurnInput(BaseModel):
    tenure_months: int = Field(ge=0, le=600)
    monthly_charges: float = Field(ge=0)
    total_charges: float = Field(ge=0)
    support_tickets: int = Field(ge=0)
    late_payments: int = Field(ge=0)
    usage_change_pct: float
    contract_type: str
    payment_method: str

class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Enter a valid email address")
        return normalized


class UserOut(BaseModel):
    email: str
