from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.admin import Report
from app.models.mixins import utcnow
from app.models.payment import Payment
from app.models.service import Service
from app.models.unlock import ContactUnlock
from app.models.user import User
from app.models.vendor import Vendor
from app.schemas.payment import PaymentOut
from app.schemas.service import ServiceOut, ServiceUpdate
from app.schemas.vendor import AdminVendorOut, VendorStatusUpdate
from app.services.audit import record_admin_action
from app.services.presenters import payment_out, service_out, vendor_admin
from app.services.pricing import (
    KEY_PACKAGE_PAISE,
    KEY_PACKAGE_PROFILES,
    KEY_REGISTRATION,
    get_pricing,
    set_pricing,
)
from app.routes.payments import PricingOut, pricing_out
from app.utils.deps import require_admin
from app.utils.slug import slugify

router = APIRouter(prefix="/api/admin", tags=["admin"])


class ServiceCreate(BaseModel):
    name_en: str = Field(min_length=2, max_length=100)
    name_hi: str = Field(min_length=1, max_length=100)
    icon: str = Field(default="bi-tools", max_length=60, pattern=r"^bi-[a-z0-9-]+$")


class PricingUpdate(BaseModel):
    vendor_registration_fee_paise: int | None = Field(default=None, ge=0, le=10_000_000)
    contact_unlock_package_paise: int | None = Field(default=None, ge=0, le=10_000_000)
    contact_unlock_package_profiles: int | None = Field(default=None, ge=1, le=20)


class ReportOut(BaseModel):
    id: int
    vendor_id: int
    reason: str
    status: str
    reporter_user_id: int


class ReportStatusUpdate(BaseModel):
    status: str = Field(pattern="^(open|reviewing|closed)$")


class UnlockAdminOut(BaseModel):
    id: int
    customer_id: int
    vendor_id: int
    payment_id: int


@router.get("/vendors", response_model=list[AdminVendorOut])
def list_vendors(
    status: str | None = Query(default=None, pattern="^(pending|approved|rejected|suspended)$"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(Vendor).order_by(Vendor.id)
    if status:
        stmt = stmt.where(Vendor.approval_status == status)
    return [vendor_admin(v) for v in db.scalars(stmt).unique()]


@router.get("/vendors/pending", response_model=list[AdminVendorOut])
def pending_vendors(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    stmt = select(Vendor).where(Vendor.approval_status == "pending").order_by(Vendor.id)
    return [vendor_admin(v) for v in db.scalars(stmt).unique()]


@router.patch("/vendors/{vendor_id}/status", response_model=AdminVendorOut)
def set_vendor_status(
    vendor_id: int,
    payload: VendorStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    vendor = db.get(Vendor, vendor_id)
    if vendor is None:
        raise HTTPException(404, "Vendor not found.")
    if payload.approval_status is None:
        raise HTTPException(422, "approval_status is required.")
    if payload.approval_status == "approved" and vendor.registration_status not in ("paid", "waived"):
        raise HTTPException(409, "Vendor must complete the registration fee before approval.")
    old = vendor.approval_status
    vendor.approval_status = payload.approval_status
    vendor.updated_at = utcnow()
    record_admin_action(
        db, admin.id, "vendor", vendor.id, f"status:{old}->{payload.approval_status}", payload.notes
    )
    db.commit()
    db.refresh(vendor)
    return vendor_admin(vendor)


@router.get("/services", response_model=list[ServiceOut])
def list_all_services(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [service_out(s) for s in db.scalars(select(Service).order_by(Service.id))]


@router.post("/services", response_model=ServiceOut, status_code=201)
def create_service(payload: ServiceCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    slug = slugify(payload.name_en)
    if db.scalar(select(Service.id).where(Service.slug == slug)) is not None:
        raise HTTPException(409, "A category with this name already exists.")
    service = Service(name_en=payload.name_en.strip(), name_hi=payload.name_hi.strip(), slug=slug, icon=payload.icon, is_active=True)
    db.add(service)
    db.flush()
    record_admin_action(db, admin.id, "service", service.id, "create", service.name_en)
    db.commit()
    db.refresh(service)
    return service_out(service)


@router.patch("/services/{service_id}", response_model=ServiceOut)
def update_service(service_id: int, payload: ServiceUpdate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    service = db.get(Service, service_id)
    if service is None:
        raise HTTPException(404, "Service category not found.")
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is not None:
            setattr(service, field, value.strip() if isinstance(value, str) else value)
    record_admin_action(db, admin.id, "service", service.id, "update", ",".join(data.keys()))
    db.commit()
    db.refresh(service)
    return service_out(service)


@router.get("/pricing", response_model=PricingOut)
def read_pricing(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return pricing_out(get_pricing(db))


@router.patch("/pricing", response_model=PricingOut)
def update_pricing(payload: PricingUpdate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    updates = payload.model_dump(exclude_none=True)
    key_map = {
        "vendor_registration_fee_paise": KEY_REGISTRATION,
        "contact_unlock_package_paise": KEY_PACKAGE_PAISE,
        "contact_unlock_package_profiles": KEY_PACKAGE_PROFILES,
    }
    for field, value in updates.items():
        set_pricing(db, key_map[field], value)
        record_admin_action(db, admin.id, "pricing", 0, f"set:{key_map[field]}", str(value))
    db.commit()
    return pricing_out(get_pricing(db))


@router.get("/payments", response_model=list[PaymentOut])
def list_payments(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Payment).order_by(Payment.id.desc()).limit(200))
    return [payment_out(p) for p in rows]


@router.get("/unlocks", response_model=list[UnlockAdminOut])
def list_unlocks(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(ContactUnlock).order_by(ContactUnlock.id.desc()).limit(200))
    return [UnlockAdminOut(id=r.id, customer_id=r.customer_id, vendor_id=r.vendor_id, payment_id=r.payment_id) for r in rows]


@router.get("/reports", response_model=list[ReportOut])
def list_reports(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(Report).order_by(Report.id.desc()))
    return [ReportOut(id=r.id, vendor_id=r.vendor_id, reason=r.reason, status=r.status, reporter_user_id=r.reporter_user_id) for r in rows]


@router.patch("/reports/{report_id}", response_model=ReportOut)
def update_report(report_id: int, payload: ReportStatusUpdate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(404, "Report not found.")
    report.status = payload.status
    if payload.status == "closed":
        report.resolved_at = utcnow()
    record_admin_action(db, admin.id, "report", report.id, f"status:{payload.status}")
    db.commit()
    return ReportOut(id=report.id, vendor_id=report.vendor_id, reason=report.reason, status=report.status, reporter_user_id=report.reporter_user_id)
