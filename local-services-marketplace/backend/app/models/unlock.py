from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import IdMixin, timestamptz


class ContactUnlock(IdMixin, Base):
    """One row = one customer's paid access to one vendor's contact details."""
    __tablename__ = "contact_unlocks"
    __table_args__ = (UniqueConstraint("customer_id", "vendor_id", name="uq_customer_vendor_unlock"),)

    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True)
    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id"), nullable=False, index=True)
    unlocked_at = timestamptz()

    vendor = relationship("Vendor", lazy="joined")
