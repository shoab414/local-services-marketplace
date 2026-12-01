"""Eligibility and search rules for vendors. Used by public search, unlocks and contact checks."""
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.vendor import Vendor, VendorServiceArea
from app.models.service import VendorService

ELIGIBLE_REGISTRATION = ("paid", "waived")


def eligible_filters(service_id: int | None, city: str | None, area: str | None) -> list:
    """Conditions a vendor must meet to appear in customer results."""
    conditions = [
        Vendor.approval_status == "approved",
        Vendor.registration_status.in_(ELIGIBLE_REGISTRATION),
    ]
    if service_id is not None:
        conditions.append(
            Vendor.vendor_services.any(VendorService.service_id == service_id)
        )
    if city:
        area_conditions = [func.lower(VendorServiceArea.city) == city.strip().lower()]
        if area:
            area_conditions.append(func.lower(VendorServiceArea.area) == area.strip().lower())
        conditions.append(Vendor.service_areas.any(and_(*area_conditions)))
    return conditions


def search_vendors(
    db: Session,
    service_id: int | None,
    city: str,
    area: str | None,
    page: int,
    page_size: int,
) -> tuple[list[Vendor], int]:
    conditions = eligible_filters(service_id, city, area)
    total = db.scalar(select(func.count(Vendor.id)).where(*conditions)) or 0
    stmt = (
        select(Vendor)
        .where(*conditions)
        .order_by(Vendor.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(stmt).unique()), total


def is_publicly_eligible(vendor: Vendor) -> bool:
    return vendor.approval_status == "approved" and vendor.registration_status in ELIGIBLE_REGISTRATION
