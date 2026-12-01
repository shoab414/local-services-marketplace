from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.service import Service


def list_services(db: Session, include_inactive: bool = False) -> list[Service]:
    stmt = select(Service).order_by(Service.id)
    if not include_inactive:
        stmt = stmt.where(Service.is_active.is_(True))
    return list(db.scalars(stmt))


def get_active_service(db: Session, service_id: int) -> Service | None:
    service = db.get(Service, service_id)
    if service is None or not service.is_active:
        return None
    return service
