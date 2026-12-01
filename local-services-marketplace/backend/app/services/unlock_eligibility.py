"""Which vendors a customer can still unlock with a package."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.unlock import ContactUnlock
from app.models.vendor import Vendor
from app.services.vendor_search import eligible_filters


def unlockable_vendor_stmt(customer_id: int, service_id: int, city: str, area: str | None):
    already = select(ContactUnlock.vendor_id).where(ContactUnlock.customer_id == customer_id)
    return (
        select(Vendor.id)
        .where(*eligible_filters(service_id, city, area), Vendor.id.not_in(already))
        .order_by(Vendor.id)
    )


def count_unlockable_vendors(db: Session, customer_id: int, service_id: int, city: str, area: str | None) -> int:
    return len(list(db.scalars(unlockable_vendor_stmt(customer_id, service_id, city, area))))


def count_eligible_vendors(db: Session, service_id: int, city: str, area: str | None) -> int:
    """All approved, paid vendors in scope, ignoring what this customer already unlocked."""
    stmt = select(Vendor.id).where(*eligible_filters(service_id, city, area))
    return len(list(db.scalars(stmt)))
