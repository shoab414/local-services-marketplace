"""Eligibility and search rules for vendors. Used by public search, unlocks and contact checks."""
from math import asin, cos, radians, sin, sqrt

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.vendor import Vendor, VendorGeoLocation, VendorServiceArea
from app.models.service import VendorService

ELIGIBLE_REGISTRATION = ("paid", "waived")
NEARBY_RADIUS_KM = 10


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


def search_nearby_area_vendors(
    db: Session,
    service_id: int,
    city: str,
    area: str,
    page: int,
    page_size: int,
) -> tuple[list[tuple[Vendor, float | None]], int, str | None, str | None, str | None]:
    """Find service vendors within 10 km of the selected area's mapped location."""
    city_key = city.strip().lower()
    area_key = area.strip().lower()
    target_locations = list(
        db.scalars(
            select(VendorGeoLocation)
            .join(Vendor, Vendor.id == VendorGeoLocation.vendor_id)
            .where(
                *eligible_filters(None, city, area),
                func.lower(VendorGeoLocation.city) == city_key,
                func.lower(VendorGeoLocation.area) == area_key,
            )
        )
    )
    if not target_locations:
        return [], 0, None, None, None

    target_latitude = sum(location.latitude for location in target_locations) / len(target_locations)
    target_longitude = sum(location.longitude for location in target_locations) / len(target_locations)
    nearby, total, nearest_vendor = _search_within_radius(
        db, service_id, target_latitude, target_longitude, page, page_size
    )
    if nearest_vendor is None:
        return [], 0, None, None, None

    nearest_location = nearest_vendor.location
    return (
        nearby,
        total,
        nearest_location.city,
        nearest_location.area,
        nearest_location.landmark,
    )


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
) -> tuple[list[tuple[Vendor, float | None]], int, str | None, str | None, str | None, bool]:
    """Find vendors within 10 km of GPS and report the matched provider area."""
    location_candidates = list(
        db.execute(
            select(Vendor, VendorGeoLocation)
            .join(VendorGeoLocation)
            .where(*eligible_filters(None, None, None))
        )
    )
    if not location_candidates:
        return [], 0, None, None, None, False

    nearest_location = min(
        location_candidates,
        key=lambda candidate: _distance_km(
            latitude,
            longitude,
            candidate[1].latitude,
            candidate[1].longitude,
        ),
    )[1]

    nearby, total, nearest_vendor = _search_within_radius(
        db, service_id, latitude, longitude, page, page_size
    )
    area_vendors = list(
        db.scalars(
            select(Vendor)
            .where(*eligible_filters(service_id, nearest_location.city, nearest_location.area))
            .order_by(Vendor.id)
        ).unique()
    ) if service_id is not None else []
    has_in_range_area_vendor = any(
        vendor.location is not None
        and _distance_km(
            latitude,
            longitude,
            vendor.location.latitude,
            vendor.location.longitude,
        ) <= NEARBY_RADIUS_KM
        for vendor in area_vendors
    )
    fallback = bool(total and service_id is not None and not has_in_range_area_vendor)
    if fallback:
        if nearest_vendor is None or nearest_vendor.location is None:
            raise RuntimeError("A nearby vendor result is missing its mapped location.")
        nearest_location = nearest_vendor.location
    return (
        nearby,
        total,
        nearest_location.city,
        nearest_location.area,
        nearest_location.landmark,
        fallback,
    )


def _search_within_radius(
    db: Session,
    service_id: int | None,
    latitude: float,
    longitude: float,
    page: int,
    page_size: int,
) -> tuple[list[tuple[Vendor, float]], int, Vendor | None]:
    candidates = list(
        db.execute(
            select(Vendor, VendorGeoLocation)
            .join(VendorGeoLocation)
            .where(*eligible_filters(service_id, None, None))
        )
    )
    ranked = []
    for vendor, location in candidates:
        distance = _distance_km(latitude, longitude, location.latitude, location.longitude)
        if distance <= NEARBY_RADIUS_KM:
            ranked.append((vendor, distance))
    ranked.sort(key=lambda result: (result[1], result[0].id))
    start = (page - 1) * page_size
    return (
        [(vendor, round(distance, 1)) for vendor, distance in ranked[start : start + page_size]],
        len(ranked),
        ranked[0][0] if ranked else None,
    )


def is_publicly_eligible(vendor: Vendor) -> bool:
    return vendor.approval_status == "approved" and vendor.registration_status in ELIGIBLE_REGISTRATION
