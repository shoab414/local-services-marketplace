from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import IdMixin, timestamptz, utcnow
from app.models.service import VendorService

APPROVAL_STATUSES = ("pending", "approved", "rejected", "suspended")
REGISTRATION_STATUSES = ("pending", "paid", "failed", "waived", "refunded")


class Vendor(IdMixin, Base):
    __tablename__ = "vendors"
    __table_args__ = (
        CheckConstraint("approval_status IN ('pending','approved','rejected','suspended')", name="ck_vendor_approval"),
        CheckConstraint(
            "registration_status IN ('pending','paid','failed','waived','refunded')", name="ck_vendor_registration"
        ),
        CheckConstraint("experience_years IS NULL OR experience_years >= 0", name="ck_vendor_experience"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    approval_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    registration_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    created_at = timestamptz()
    updated_at = timestamptz(onupdate=utcnow)

    user = relationship("User", lazy="joined")
    vendor_services: Mapped[list[VendorService]] = relationship(
        lazy="selectin", cascade="all, delete-orphan"
    )
    service_areas: Mapped[list["VendorServiceArea"]] = relationship(
        lazy="selectin", cascade="all, delete-orphan"
    )
    location: Mapped["VendorGeoLocation | None"] = relationship(
        back_populates="vendor", uselist=False, lazy="selectin", cascade="all, delete-orphan"
    )

    @property
    def services(self):
        return [vs.service for vs in self.vendor_services]


class VendorServiceArea(IdMixin, Base):
    __tablename__ = "vendor_service_areas"
    __table_args__ = (UniqueConstraint("vendor_id", "city", "area", name="uq_vendor_area"),)

    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    area: Mapped[str] = mapped_column(String(120), nullable=False)
    postal_code: Mapped[str | None] = mapped_column(String(12), nullable=True)


class VendorGeoLocation(IdMixin, Base):
    __tablename__ = "vendor_geo_locations"
    __table_args__ = (
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="ck_vendor_geo_latitude"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="ck_vendor_geo_longitude"),
    )

    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    area: Mapped[str] = mapped_column(String(120), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    landmark: Mapped[str] = mapped_column(String(160), nullable=False)

    vendor: Mapped[Vendor] = relationship(back_populates="location")
