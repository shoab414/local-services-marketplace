"""Import every model so SQLAlchemy metadata knows all tables."""
from app.models.admin import AdminAction, AppSetting, Report
from app.models.payment import Payment
from app.models.service import Service, VendorService
from app.models.unlock import ContactUnlock
from app.models.user import User
from app.models.vendor import Vendor, VendorGeoLocation, VendorServiceArea

__all__ = [
    "AdminAction", "AppSetting", "Report", "Payment", "Service", "VendorService",
    "ContactUnlock", "User", "Vendor", "VendorGeoLocation", "VendorServiceArea",
]
