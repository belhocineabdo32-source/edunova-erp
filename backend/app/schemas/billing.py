from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from app.models.billing import ContractStatus, InvoiceStatus, PaymentMethod


class ContractCreate(BaseModel):
    enrollment_id: str
    currency: str = Field(default="DZD", max_length=10)
    base_amount: Decimal = Field(ge=0)
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    registration_fee: Decimal = Field(default=Decimal("0"), ge=0)
    due_date: date


class ContractResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    school_id: str
    enrollment_id: str
    currency: str
    base_amount: Decimal
    discount_amount: Decimal
    registration_fee: Decimal
    status: ContractStatus
    created_at: datetime


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    school_id: str
    contract_id: str
    number: str
    due_date: date
    amount: Decimal
    balance: Decimal
    status: InvoiceStatus
    created_at: datetime


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    method: PaymentMethod
    reference: str | None = Field(default=None, max_length=100)


class PaymentResponse(PaymentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    school_id: str
    invoice_id: str
    paid_at: datetime
