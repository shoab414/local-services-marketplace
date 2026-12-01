"""Convert ORM objects into response schemas. Each shape is built explicitly so private fields cannot leak."""
from app.models.payment import Payment
from app.models.service import Service
from app.models.user import User
from app.models.vendor import Vendor
from app.schemas.payment import PaymentOut
from app.schemas.service import ServiceOut
from app.schemas.user import UserOut
from app.schemas.vendor import (
    AdminVendorOut,
    AreaOut,
    GeoLocationOut,
    VendorContact,
    VendorOwnerOut,
    VendorPublic,
)


def mask_phone(phone: str) -> str:
    return f"{phone[:3]}XXXXX{phone[-2:]}" if len(phone) >= 10 else "XXXX"


def service_out(service: Service) -> ServiceOut:
    return ServiceOut.model_validate(service)


def area_out(area) -> AreaOut:
    return AreaOut(city=area.city, area=area.area, postal_code=area.postal_code)


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        phone_masked=mask_phone(user.phone),
        email=user.email,
        role=user.role,
        is_active=user.is_active,
    )


def vendor_public(vendor: Vendor, distance_km: float | None = None) -> VendorPublic:
    return VendorPublic(
        id=vendor.id,
        business_name=vendor.business_name,
        description=vendor.description,
        experience_years=vendor.experience_years,
        services=[service_out(s) for s in vendor.services],
        areas=[area_out(a) for a in vendor.service_areas],
        distance_km=distance_km,
        nearby_landmark=vendor.location.landmark if vendor.location else None,
    )


def vendor_owner(vendor: Vendor) -> VendorOwnerOut:
    return VendorOwnerOut(
        id=vendor.id,
        business_name=vendor.business_name,
        description=vendor.description,
        experience_years=vendor.experience_years,
        approval_status=vendor.approval_status,
        registration_status=vendor.registration_status,
        services=[service_out(s) for s in vendor.services],
        areas=[area_out(a) for a in vendor.service_areas],
        location=GeoLocationOut.model_validate(vendor.location) if vendor.location else None,
        updated_at=vendor.updated_at,
    )


def vendor_admin(vendor: Vendor) -> AdminVendorOut:
    base = vendor_owner(vendor).model_dump()
    return AdminVendorOut(**base, phone=vendor.user.phone, email=vendor.user.email, user_id=vendor.user_id)


def vendor_contact(vendor: Vendor) -> VendorContact:
    return VendorContact(
        vendor_id=vendor.id,
        business_name=vendor.business_name,
        contact_phone=vendor.user.phone,
        contact_email=vendor.user.email,
    )


def payment_out(payment: Payment) -> PaymentOut:
    return PaymentOut.model_validate(payment)
