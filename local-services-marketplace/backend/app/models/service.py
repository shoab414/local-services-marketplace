from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import IdMixin


class Service(IdMixin, Base):
    """Service category with English and Hindi labels."""
    __tablename__ = "services"

    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    icon: Mapped[str] = mapped_column(String(60), nullable=False, default="bi-tools")
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)


class VendorService(IdMixin, Base):
    __tablename__ = "vendor_services"
    __table_args__ = (UniqueConstraint("vendor_id", "service_id", name="uq_vendor_service"),)

    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), nullable=False, index=True)

    service: Mapped[Service] = relationship(lazy="joined")
