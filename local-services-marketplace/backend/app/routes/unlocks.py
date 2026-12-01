from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.unlock import ContactUnlock
from app.models.user import User
from app.schemas.unlock import UnlockCreate, UnlockedVendorOut, UnlockResult
from app.services.payments import PaymentError
from app.services.presenters import vendor_public
from app.services.unlocks import apply_package, customer_unlocks
from app.utils.deps import require_customer

router = APIRouter(tags=["unlocks"])


def _unlocked_out(row: ContactUnlock) -> UnlockedVendorOut:
    base = vendor_public(row.vendor).model_dump()
    return UnlockedVendorOut(**base, unlocked_at=row.unlocked_at)


@router.post("/api/unlocks", response_model=UnlockResult)
def create_unlock(payload: UnlockCreate, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    try:
        payment, rows, granted, shortfall = apply_package(db, user, payload.payment_id)
        db.commit()
    except PaymentError as err:
        db.rollback()
        raise HTTPException(err.status_code, err.detail)
    if granted == 0:
        message = "No providers were unlocked."
    elif shortfall:
        message = f"Unlocked {granted} of {payment.package_profiles} providers. Not enough eligible providers were left."
    else:
        message = f"Unlocked {granted} providers. You can now see their contact details."
    return UnlockResult(
        payment_id=payment.id,
        requested_profiles=payment.package_profiles,
        granted_profiles=granted,
        shortfall=shortfall,
        message=message,
        unlocked_vendors=[_unlocked_out(r) for r in rows],
    )


@router.get("/api/customers/me/unlocked", response_model=list[UnlockedVendorOut])
def my_unlocked(user: User = Depends(require_customer), db: Session = Depends(get_db)):
    return [_unlocked_out(r) for r in customer_unlocks(db, user.id)]
