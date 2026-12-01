from datetime import datetime

from pydantic import BaseModel

from app.schemas.vendor import VendorPublic


class UnlockCreate(BaseModel):
    payment_id: int


class UnlockedVendorOut(VendorPublic):
    unlocked_at: datetime


class UnlockResult(BaseModel):
    payment_id: int
    requested_profiles: int
    granted_profiles: int
    shortfall: bool
    message: str
    unlocked_vendors: list[UnlockedVendorOut]
