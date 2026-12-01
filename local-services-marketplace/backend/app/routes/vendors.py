from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.admin import Report
from app.models.service import Service, VendorService
from app.models.unlock import ContactUnlock
from app.models.user import User
from app.models.vendor import Vendor, VendorServiceArea
from app.schemas.vendor import (
    VendorContact,
    VendorOwnerOut,
    VendorPublic,
    VendorRegisterRequest,
    VendorUpdateRequest,
)
from app.services.catalogue import list_services
from app.services.presenters import vendor_contact, vendor_owner, vendor_public
from app.services.vendor_search import is_publicly_eligible, search_vendors
from app.utils.deps import get_current_user, require_customer, require_vendor
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/vendors", tags=["vendors"])


class ReportIn(BaseModel):
    reason: str = Field(min_length=10, max_length=1000)


class PagedVendors(BaseModel):
    items: list[VendorPublic]
    total: int
    page: int
    page_size: int


def _validate_services(db: Session, service_ids: list[int]) -> list[Service]:
    active = {s.id: s for s in list_services(db)}
    missing = [sid for sid in service_ids if sid not in active]
    if missing:
        raise HTTPException(422, f"Unknown or inactive service id(s): {missing}")
    return [active[sid] for sid in service_ids]


def _apply_services_and_areas(db: Session, vendor: Vendor, service_ids: list[int] | None, areas: list | None) -> None:
    if service_ids is not None:
        _validate_services(db, service_ids)
        vendor.vendor_services.clear()
        db.flush()
        for sid in service_ids:
            vendor.vendor_services.append(VendorService(service_id=sid))
    if areas is not None:
        vendor.service_areas.clear()
        db.flush()
        seen = set()
        for a in areas:
            key = (a.city.strip().lower(), a.area.strip().lower())
            if key in seen:
                continue
            seen.add(key)
            vendor.service_areas.append(
                VendorServiceArea(city=a.city.strip(), area=a.area.strip(), postal_code=a.postal_code)
            )


def _load_vendor(db: Session, vendor_id: int) -> Vendor | None:
    return db.get(Vendor, vendor_id)


@router.post("/register", response_model=VendorOwnerOut, status_code=status.HTTP_201_CREATED)
def register_vendor(payload: VendorRegisterRequest, user: User = Depends(require_vendor), db: Session = Depends(get_db)):
    if db.scalar(select(Vendor.id).where(Vendor.user_id == user.id)) is not None:
        raise HTTPException(409, "You already have a vendor profile.")
    vendor = Vendor(
        user_id=user.id,
        business_name=payload.business_name.strip(),
        description=(payload.description or "").strip() or None,
        experience_years=payload.experience_years,
        approval_status="pending",
        registration_status="pending",
    )
    db.add(vendor)
    db.flush()
    _apply_services_and_areas(db, vendor, payload.service_ids, payload.areas)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This profile could not be saved because it conflicts with an existing one.")
    db.refresh(vendor)
    return vendor_owner(vendor)


@router.get("/me", response_model=VendorOwnerOut)
def my_vendor_profile(user: User = Depends(require_vendor), db: Session = Depends(get_db)):
    vendor = db.scalar(select(Vendor).where(Vendor.user_id == user.id))
    if vendor is None:
        raise HTTPException(404, "You have not created a vendor profile yet.")
    return vendor_owner(vendor)


@router.patch("/me", response_model=VendorOwnerOut)
def update_my_vendor_profile(payload: VendorUpdateRequest, user: User = Depends(require_vendor), db: Session = Depends(get_db)):
    vendor = db.scalar(select(Vendor).where(Vendor.user_id == user.id))
    if vendor is None:
        raise HTTPException(404, "You have not created a vendor profile yet.")
    data = payload.model_dump(exclude_unset=True)
    if "business_name" in data and data["business_name"] is not None:
        vendor.business_name = data["business_name"].strip()
    if "description" in data:
        vendor.description = (data["description"] or "").strip() or None
    if "experience_years" in data:
        vendor.experience_years = data["experience_years"]
    _apply_services_and_areas(
        db,
        vendor,
        data.get("service_ids") if "service_ids" in data else None,
        payload.areas if "areas" in data else None,
    )
    db.commit()
    db.refresh(vendor)
    return vendor_owner(vendor)


@router.get("", response_model=PagedVendors)
def search(
    city: str = Query(min_length=2, max_length=100, description="Required. Location-scoped search."),
    service_id: int | None = Query(default=None, ge=1),
    area: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
):
    vendors, total = search_vendors(db, service_id, city, area, page, page_size)
    return PagedVendors(
        items=[vendor_public(v) for v in vendors],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{vendor_id}", response_model=VendorPublic)
def public_vendor(vendor_id: int, db: Session = Depends(get_db)):
    vendor = _load_vendor(db, vendor_id)
    if vendor is None or not is_publicly_eligible(vendor):
        raise HTTPException(404, "Provider not found.")
    return vendor_public(vendor)


@router.get("/{vendor_id}/contact", response_model=VendorContact)
def protected_contact(vendor_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    unlocked = db.scalar(
        select(ContactUnlock.id).where(ContactUnlock.customer_id == user.id, ContactUnlock.vendor_id == vendor_id)
    )
    if unlocked is None:
        raise HTTPException(403, "Unlock this provider to see contact details.")
    vendor = _load_vendor(db, vendor_id)
    if vendor is None or not is_publicly_eligible(vendor):
        raise HTTPException(404, "Provider not available.")
    return vendor_contact(vendor)


@router.post("/{vendor_id}/report", status_code=status.HTTP_201_CREATED)
def report_vendor(vendor_id: int, payload: ReportIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    vendor = _load_vendor(db, vendor_id)
    if vendor is None:
        raise HTTPException(404, "Provider not found.")
    db.add(Report(reporter_user_id=user.id, vendor_id=vendor.id, reason=payload.reason.strip(), status="open"))
    db.commit()
    return {"message": "Thank you. Our team will review this listing."}
