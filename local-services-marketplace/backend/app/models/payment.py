from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import IdMixin, timestamptz

PURPOSES = ("vendor_registration", "contact_unlock")
PAYMENT_STATUSES = ("created", "pending", "succeeded", "failed", "refunded")


class Payment(IdMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("purpose IN ('vendor_registration','contact_unlock')", name="ck_payment_purpose"),
        CheckConstraint(
            "status IN ('created','pending','succeeded','failed','refunded')", name="ck_payment_status"
        ),
        CheckConstraint("amount_paise >= 0", name="ck_payment_amount"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(30), nullable=False)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    provider: Mapped[str] = mapped_column(String(20), nullable=False, default="test")
    provider_order_id: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    provider_payment_id: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="created")

    # Scope of what this payment buys. Used so an unlock can only apply to what was paid for.
    vendor_id: Mapped[int | None] = mapped_column(ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True)
    package_profiles: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scope_service_id: Mapped[int | None] = mapped_column(ForeignKey("services.id"), nullable=True)
    scope_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    scope_area: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Set once the package has been turned into contact_unlock rows (idempotency guard).
    unlock_applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at = timestamptz()
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
