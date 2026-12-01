from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import OrmModel
from app.schemas.service import ServiceOut


class AreaIn(BaseModel):
    city: str = Field(min_length=2, max_length=100)
    area: str = Field(min_length=2, max_length=120)
    postal_code: str | None = Field(default=None, max_length=12)


class AreaOut(OrmModel):
    city: str
    area: str
    postal_code: str | None = None


class GeoLocationIn(BaseModel):
    city: str = Field(min_length=2, max_length=100)
    area: str = Field(min_length=2, max_length=120)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    landmark: str = Field(min_length=2, max_length=160)

    @field_validator("city", "area", "landmark")
    @classmethod
    def _trim_location_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Must contain at least 2 non-whitespace characters.")
        return value


class GeoLocationOut(OrmModel):
    city: str
    area: str
    latitude: float
    longitude: float
    landmark: str


class VendorRegisterRequest(BaseModel):
    business_name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    service_ids: list[int] = Field(min_length=1, max_length=5)
    areas: list[AreaIn] = Field(min_length=1, max_length=5)
    location: GeoLocationIn | None = None

    @field_validator("service_ids")
    @classmethod
    def _unique_services(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v):
            raise ValueError("Each service can be selected only once.")
        return v


class VendorUpdateRequest(BaseModel):
    business_name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    experience_years: int | None = Field(default=None, ge=0, le=60)
    service_ids: list[int] | None = Field(default=None, min_length=1, max_length=5)
    areas: list[AreaIn] | None = Field(default=None, min_length=1, max_length=5)
    location: GeoLocationIn | None = None


class VendorPublic(BaseModel):
    """Public listing. Deliberately has NO phone, personal email or full address fields."""
    id: int
    business_name: str
    description: str | None
    experience_years: int | None
    services: list[ServiceOut]
    areas: list[AreaOut]
    distance_km: float | None = None
    nearby_landmark: str | None = None


class VendorOwnerOut(BaseModel):
    """What a vendor sees about their own profile."""
    id: int
    business_name: str
    description: str | None
    experience_years: int | None
    approval_status: str
    registration_status: str
    services: list[ServiceOut]
    areas: list[AreaOut]
    location: GeoLocationOut | None = None
    updated_at: datetime | None


class VendorContact(BaseModel):
    """Protected. Only returned after a backend check of contact_unlocks."""
    vendor_id: int
    business_name: str
    contact_phone: str
    contact_email: str | None


class AdminVendorOut(VendorOwnerOut):
    phone: str
    email: str | None
    user_id: int


class VendorStatusUpdate(BaseModel):
    approval_status: str | None = Field(default=None, pattern="^(pending|approved|rejected|suspended)$")
    notes: str | None = Field(default=None, max_length=500)
