from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.service import ServiceOut
from app.services.catalogue import list_services
from app.services.openstreetmap import OpenStreetMapLookupError, find_nearest_landmark
from app.services.presenters import service_out

router = APIRouter(prefix="/api/services", tags=["services"])


class LocationLandmarkIn(BaseModel):
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    language: Literal["en", "hi"] = "en"


class LocationLandmarkOut(BaseModel):
    landmark: str | None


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
    return {"default_city": None, "cities": [{"name": c, "areas": a} for c, a in cities.items()]}


@router.post("/locations/landmark", response_model=LocationLandmarkOut)
def get_location_landmark(payload: LocationLandmarkIn):
    try:
        landmark = find_nearest_landmark(
            payload.latitude,
            payload.longitude,
            payload.language,
        )
    except OpenStreetMapLookupError as exc:
        raise HTTPException(status_code=502, detail="openstreetmap_lookup_failed") from exc
    return LocationLandmarkOut(landmark=landmark)
