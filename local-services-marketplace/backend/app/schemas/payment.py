from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import OrmModel


class PaymentOrderCreate(BaseModel):
    purpose: Literal["vendor_registration", "contact_unlock"]
    # Scope for contact_unlock: which category and area the package is for.
    service_id: int | None = None
    city: str | None = Field(default=None, max_length=100)
    area: str | None = Field(default=None, max_length=120)


class PaymentConfirmRequest(BaseModel):
    payment_id: int


class PaymentOut(OrmModel):
    id: int
    purpose: str
    amount_paise: int
    currency: str
    provider: str
    provider_order_id: str | None
    provider_payment_id: str | None
    vendor_id: int | None
    status: str
    package_profiles: int
    scope_service_id: int | None
    scope_city: str | None
    scope_area: str | None
    unlock_applied_at: datetime | None
    created_at: datetime
    paid_at: datetime | None
