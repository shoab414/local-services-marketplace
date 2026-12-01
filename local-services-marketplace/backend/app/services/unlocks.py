"""Turns a confirmed contact_unlock payment into contact_unlock rows, once."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.mixins import utcnow
from app.models.payment import Payment
from app.models.unlock import ContactUnlock
from app.models.user import User
from app.models.vendor import Vendor
from app.services.payments import PaymentError
from app.services.unlock_eligibility import unlockable_vendor_stmt


def apply_package(db: Session, user: User, payment_id: int) -> tuple[Payment, list[ContactUnlock], int, bool]:
    """Returns (payment, unlock_rows, granted_count, shortfall_flag).

    Idempotent: if the package was already applied, returns the existing rows.
    """
    payment = db.scalar(select(Payment).where(Payment.id == payment_id).with_for_update())
    if payment is None or payment.user_id != user.id:
        raise PaymentError(404, "Payment not found.")
    if payment.purpose != "contact_unlock":
        raise PaymentError(422, "This payment is not a contact unlock package.")
    if payment.status != "succeeded":
        raise PaymentError(409, "Complete the payment before unlocking providers.")

    if payment.unlock_applied_at is not None:
        existing = list(
            db.scalars(select(ContactUnlock).where(ContactUnlock.payment_id == payment.id).order_by(ContactUnlock.id))
        )
        return payment, existing, len(existing), len(existing) < payment.package_profiles

    vendor_ids = list(
        db.scalars(
            unlockable_vendor_stmt(
                user.id, payment.scope_service_id, payment.scope_city, payment.scope_area
            ).limit(payment.package_profiles)
        )
    )
    if not vendor_ids:
        raise PaymentError(409, "No eligible providers are left to unlock in this area.")

    rows = []
    try:
        for vendor_id in vendor_ids:
            row = ContactUnlock(customer_id=user.id, vendor_id=vendor_id, payment_id=payment.id, unlocked_at=utcnow())
            db.add(row)
            rows.append(row)
        payment.unlock_applied_at = utcnow()
        db.flush()
    except IntegrityError:
        db.rollback()
        raise PaymentError(409, "Your unlock request conflicted with an earlier one. Please refresh and try again.")

    shortfall = len(rows) < payment.package_profiles
    return payment, rows, len(rows), shortfall


def customer_unlocks(db: Session, customer_id: int) -> list[ContactUnlock]:
    return list(
        db.scalars(
            select(ContactUnlock)
            .where(ContactUnlock.customer_id == customer_id)
            .order_by(ContactUnlock.unlocked_at.desc(), ContactUnlock.id.desc())
        )
    )


def has_unlocked(db: Session, customer_id: int, vendor_id: int) -> bool:
    return (
        db.scalar(
            select(ContactUnlock.id).where(
                ContactUnlock.customer_id == customer_id, ContactUnlock.vendor_id == vendor_id
            )
        )
        is not None
    )
