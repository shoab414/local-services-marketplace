from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.service import ServiceOut
from app.services.catalogue import list_services
from app.services.presenters import service_out

router = APIRouter(prefix="/api/services", tags=["services"])


@router.get("", response_model=list[ServiceOut])
def get_services(db: Session = Depends(get_db)):
    return [service_out(s) for s in list_services(db)]


@router.get("/{slug}", response_model=ServiceOut)
def get_service(slug: str, db: Session = Depends(get_db)):
    matches = [s for s in list_services(db) if s.slug == slug]
    if not matches:
        raise HTTPException(404, "Service category not found.")
    return service_out(matches[0])


@router.get("/locations/list")
def list_locations(db: Session = Depends(get_db)):
    """Cities and areas that have at least one approved vendor. Drives the location picker."""
    from sqlalchemy import select as _select
    from app.models.vendor import Vendor, VendorServiceArea
    from app.config import get_settings

    rows = db.execute(
        _select(VendorServiceArea.city, VendorServiceArea.area)
        .join(Vendor, Vendor.id == VendorServiceArea.vendor_id)
        .where(Vendor.approval_status == "approved")
        .distinct()
        .order_by(VendorServiceArea.city, VendorServiceArea.area)
    ).all()
    cities: dict[str, list[str]] = {}
    for city, area in rows:
        cities.setdefault(city, []).append(area)
    default_city = get_settings().default_city
    return {"default_city": default_city, "cities": [{"name": c, "areas": a} for c, a in cities.items()]}
