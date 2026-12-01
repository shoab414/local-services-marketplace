"""Eligibility and search rules for vendors. Used by public search, unlocks and contact checks."""
from math import asin, cos, radians, sin, sqrt

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.vendor import Vendor, VendorGeoLocation, VendorServiceArea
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


def _distance_km(latitude: float, longitude: float, other_latitude: float, other_longitude: float) -> float:
    latitude_delta = radians(other_latitude - latitude)
    longitude_delta = radians(other_longitude - longitude)
    haversine = (
        sin(latitude_delta / 2) ** 2
        + cos(radians(latitude)) * cos(radians(other_latitude)) * sin(longitude_delta / 2) ** 2
    )
    return 6371 * 2 * asin(sqrt(min(1.0, max(0.0, haversine))))


def search_nearby_vendors(
    db: Session,
    service_id: int | None,
    latitude: float,
    longitude: float,
    page: int,
    page_size: int,
) -> tuple[list[tuple[Vendor, float | None]], int, str | None, str | None, str | None]:
    """Resolve GPS to the nearest mapped provider area, then rank its matches by distance."""
    location_candidates = list(
        db.execute(
            select(Vendor, VendorGeoLocation)
            .join(VendorGeoLocation)
            .where(*eligible_filters(None, None, None))
        )
    )
    if not location_candidates:
        return [], 0, None, None, None

    nearest_location = min(
        location_candidates,
        key=lambda candidate: _distance_km(
            latitude,
            longitude,
            candidate[1].latitude,
            candidate[1].longitude,
        ),
    )[1]

    area_vendors = list(
        db.scalars(
            select(Vendor)
            .where(*eligible_filters(service_id, nearest_location.city, nearest_location.area))
            .order_by(Vendor.id)
        ).unique()
    )
    ranked = [
        (
            vendor,
            _distance_km(
                latitude,
                longitude,
                vendor.location.latitude,
                vendor.location.longitude,
            )
            if vendor.location
            else None,
        )
        for vendor in area_vendors
    ]
    ranked.sort(key=lambda result: (result[1] is None, result[1] or 0, result[0].id))
    start = (page - 1) * page_size
    return (
        [
            (vendor, round(distance, 1) if distance is not None else None)
            for vendor, distance in ranked[start : start + page_size]
        ],
        len(ranked),
        nearest_location.city,
        nearest_location.area,
        nearest_location.landmark,
    )


def is_publicly_eligible(vendor: Vendor) -> bool:
    return vendor.approval_status == "approved" and vendor.registration_status in ELIGIBLE_REGISTRATION
