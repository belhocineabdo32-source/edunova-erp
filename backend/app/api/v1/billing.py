from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_current_tenant,
    get_current_user_required,
)
from app.db.session import get_db
from app.domains.shared.current_user import ICurrentUser
from app.schemas.billing import (
    ContractCreate,
    ContractResponse,
    PaymentCreate,
    PaymentResponse,
)
from app.services.billing_service import BillingService

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.post(
    "/contracts", response_model=ContractResponse, status_code=status.HTTP_201_CREATED
)
def create_contract(
    data: ContractCreate,
    current_user: ICurrentUser = Depends(get_current_user_required),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return BillingService(db).create_contract(tenant_id, data)


@router.get("/enrollments/{enrollment_id}/contract", response_model=ContractResponse)
def get_contract(
    enrollment_id: str,
    current_user: ICurrentUser = Depends(get_current_user_required),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return BillingService(db).get_contract(enrollment_id, tenant_id)


@router.post(
    "/invoices/{invoice_id}/payments",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_payment(
    invoice_id: str,
    data: PaymentCreate,
    current_user: ICurrentUser = Depends(get_current_user_required),
    tenant_id: str = Depends(get_current_tenant),
    db: Session = Depends(get_db),
):
    return BillingService(db).record_payment(invoice_id, tenant_id, data)
