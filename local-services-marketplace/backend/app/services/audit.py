from sqlalchemy.orm import Session

from app.models.admin import AdminAction


def record_admin_action(db: Session, admin_user_id: int, target_type: str, target_id: int, action: str, notes: str | None = None) -> None:
    db.add(
        AdminAction(
            admin_user_id=admin_user_id,
            target_type=target_type,
            target_id=target_id,
            action=action,
            notes=notes,
        )
    )
