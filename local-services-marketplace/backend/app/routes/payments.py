from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.connection import get_db
from app.models.payment import Payment
from app.models.user import User
from app.schemas.payment import PaymentConfirmRequest, PaymentOrderCreate, PaymentOut
from app.services.catalogue import get_active_service
from app.services.payments import PaymentError, confirm_test_payment, create_order
from app.services.presenters import payment_out
from app.services.pricing import Pricing, get_pricing
from app.utils.deps import get_current_user

router = APIRouter(prefix="/api/payments", tags=["payments"])


class PricingOut(BaseModel):
    vendor_registration_fee_paise: int
    contact_unlock_package_paise: int
    contact_unlock_package_profiles: int
    payment_mode: str


def pricing_out(p: Pricing) -> PricingOut:
    return PricingOut(
        vendor_registration_fee_paise=p.vendor_registration_fee_paise,
        contact_unlock_package_paise=p.contact_unlock_package_paise,
        contact_unlock_package_profiles=p.contact_unlock_package_profiles,
        payment_mode=get_settings().payment_mode,
    )


@router.get("/pricing", response_model=PricingOut)
def public_pricing(db: Session = Depends(get_db)):
    """Shown before checkout so the customer sees the exact price and profile count."""
    return pricing_out(get_pricing(db))


@router.post("/test-order", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def create_test_order(
    payload: PaymentOrderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if get_settings().payment_mode != "test":
        raise HTTPException(404, "Not found.")
    service = None
    if payload.purpose == "contact_unlock":
        if payload.service_id is None:
            raise HTTPException(422, "Choose a service category.")
        service = get_active_service(db, payload.service_id)
        if service is None:
            raise HTTPException(404, "Service category not found.")
    try:
        payment = create_order(
            db, user, payload.purpose, get_pricing(db),
            service=service, city=payload.city, area=payload.area,
        )
        db.commit()
    except PaymentError as err:
        db.rollback()
        raise HTTPException(err.status_code, err.detail)
    db.refresh(payment)
    return payment_out(payment)


@router.post("/test-confirm", response_model=PaymentOut)
def confirm_payment(
    payload: PaymentConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Simulated payment completion. Exists only when PAYMENT_MODE=test, and only for the payment's owner."""
    try:
        payment = confirm_test_payment(db, user, payload.payment_id, get_settings().payment_mode)
        db.commit()
    except PaymentError as err:
        db.rollback()
        raise HTTPException(err.status_code, err.detail)
    db.refresh(payment)
    return payment_out(payment)


@router.get("/me", response_model=list[PaymentOut])
def my_payments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Payment).filter(Payment.user_id == user.id).order_by(Payment.id.desc()).limit(50).all()
    return [payment_out(p) for p in rows]
