"""Payment records. In this local phase every payment is provider='test'.

Rules enforced here (never in the browser):
- Only the owner of a payment can see or confirm it.
- A payment's amount, purpose and scope are fixed when the order is created.
- Confirming a payment is idempotent: confirming twice never creates a second success.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.payment import Payment
from app.models.service import Service
from app.models.user import User
from app.models.vendor import Vendor, VendorServiceArea
from app.models.service import VendorService
from app.services.pricing import Pricing
from app.services.unlock_eligibility import count_eligible_vendors, count_unlockable_vendors


class PaymentError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def create_order(
    db: Session,
    user: User,
    purpose: str,
    pricing: Pricing,
    service: Service | None = None,
    city: str | None = None,
    area: str | None = None,
) -> Payment:
    if purpose == "vendor_registration":
        if user.role != "vendor":
            raise PaymentError(403, "Only vendor accounts can pay the registration fee.")
        vendor = db.query(Vendor).filter(Vendor.user_id == user.id).one_or_none()
        if vendor is None:
            raise PaymentError(409, "Create your vendor profile before paying the registration fee.")
        if vendor.registration_status == "paid":
            raise PaymentError(409, "Your registration fee is already paid.")
        payment = Payment(
            user_id=user.id,
            purpose=purpose,
            amount_paise=pricing.vendor_registration_fee_paise,
            currency="INR",
            provider="test",
            status="created",
            vendor_id=vendor.id,
        )
    elif purpose == "contact_unlock":
        if user.role != "customer":
            raise PaymentError(403, "Only customer accounts can buy contact unlocks.")
        if service is None or not city:
            raise PaymentError(422, "Choose a service category and city before paying.")
        if count_eligible_vendors(db, service.id, city, area) == 0:
            raise PaymentError(409, "No providers are listed for this category and area yet.")
        available = count_unlockable_vendors(db, user.id, service.id, city, area)
        if available == 0:
            raise PaymentError(409, "You have already unlocked every matching provider in this area.")
        if available < pricing.contact_unlock_package_profiles:
            raise PaymentError(
                409,
                f"Only {available} matching provider(s) are available in this area right now, "
                f"fewer than the {pricing.contact_unlock_package_profiles} in the package. "
                "Try another area or category.",
            )
        payment = Payment(
            user_id=user.id,
            purpose=purpose,
            amount_paise=pricing.contact_unlock_package_paise,
            currency="INR",
            provider="test",
            status="created",
            package_profiles=pricing.contact_unlock_package_profiles,
            scope_service_id=service.id,
            scope_city=city,
            scope_area=area,
        )
    else:
        raise PaymentError(422, "Unknown payment purpose.")

    db.add(payment)
    db.flush()
    payment.provider_order_id = f"test_order_{uuid.uuid4().hex[:16]}"
    return payment


def confirm_test_payment(db: Session, user: User, payment_id: int, payment_mode: str) -> Payment:
    if payment_mode != "test":
        raise PaymentError(404, "Not found.")
    payment = db.get(Payment, payment_id)
    if payment is None or payment.user_id != user.id:
        # Same answer for "missing" and "belongs to someone else": do not reveal other users' payments.
        raise PaymentError(404, "Payment not found.")
    if payment.status == "succeeded":
        return payment  # idempotent: already confirmed
    if payment.status not in ("created", "pending"):
        raise PaymentError(409, f"This payment cannot be confirmed (status: {payment.status}).")

    payment.status = "succeeded"
    payment.provider_payment_id = f"test_pay_{uuid.uuid4().hex[:16]}"
    payment.paid_at = datetime.now(timezone.utc)
    if payment.purpose == "vendor_registration" and payment.vendor_id:
        vendor = db.get(Vendor, payment.vendor_id)
        if vendor is not None:
            vendor.registration_status = "paid"
    return payment
