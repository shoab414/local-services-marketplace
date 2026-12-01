"""Pricing is configurable. Admin overrides in app_settings win over env/config defaults."""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.admin import AppSetting

KEY_REGISTRATION = "vendor_registration_fee_paise"
KEY_PACKAGE_PAISE = "contact_unlock_package_paise"
KEY_PACKAGE_PROFILES = "contact_unlock_package_profiles"


@dataclass(frozen=True)
class Pricing:
    vendor_registration_fee_paise: int
    contact_unlock_package_paise: int
    contact_unlock_package_profiles: int


def get_pricing(db: Session) -> Pricing:
    s = get_settings()
    defaults = {
        KEY_REGISTRATION: s.vendor_registration_fee_paise,
        KEY_PACKAGE_PAISE: s.contact_unlock_package_paise,
        KEY_PACKAGE_PROFILES: s.contact_unlock_package_profiles,
    }
    rows = {row.key: row.value for row in db.query(AppSetting).all()}
    values = {k: int(rows.get(k, v)) for k, v in defaults.items()}
    return Pricing(
        vendor_registration_fee_paise=values[KEY_REGISTRATION],
        contact_unlock_package_paise=values[KEY_PACKAGE_PAISE],
        contact_unlock_package_profiles=values[KEY_PACKAGE_PROFILES],
    )


def set_pricing(db: Session, key: str, value: int) -> None:
    from app.models.mixins import utcnow

    row = db.get(AppSetting, key)
    if row is None:
        db.add(AppSetting(key=key, value=str(value), updated_at=utcnow()))
    else:
        row.value = str(value)
        row.updated_at = utcnow()
