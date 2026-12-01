from pydantic import BaseModel

from app.schemas.common import OrmModel


class ServiceOut(OrmModel):
    id: int
    name_en: str
    name_hi: str
    slug: str
    icon: str
    is_active: bool


class ServiceUpdate(BaseModel):
    name_en: str | None = None
    name_hi: str | None = None
    icon: str | None = None
    is_active: bool | None = None
