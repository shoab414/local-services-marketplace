"""Seed local test data: service categories, one admin, one customer and demo vendors in Haldwani.

Usage (from backend/):  python seed.py
Re-running is safe: existing rows are skipped.

All phone numbers and vendor listings are FAKE test data. Do not use real personal contact data here.
"""
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.connection import get_engine, get_session_factory
from app.models import Payment, Service, User, Vendor, VendorService, VendorServiceArea
from app.utils.security import hash_password
from app.utils.slug import slugify

CATEGORIES = [
    ("Plumber", "प्लंबर", "bi-droplet"),
    ("Electrician", "इलेक्ट्रीशियन", "bi-lightning-charge"),
    ("Painter", "पेंटर", "bi-paint-bucket"),
    ("Carpenter", "बढ़ई", "bi-hammer"),
    ("Mechanic", "मैकेनिक", "bi-wrench-adjustable"),
    ("Labour / Helper", "मजदूर / सहायक", "bi-people"),
    ("Cleaning Services", "सफाई सेवाएं", "bi-stars"),
    ("Home Services", "घरेलू सेवाएं", "bi-house-heart"),
    ("AC & Appliance Repair", "AC और उपकरण मरम्मत", "bi-snow"),
    ("Welding", "वेल्डिंग", "bi-fire"),
    ("Construction Worker", "निर्माण श्रमिक", "bi-bricks"),
    ("Other Services", "अन्य सेवाएं", "bi-three-dots"),
]

HALDWANI_AREAS = ["Kathgodam", "Gaulapar", "Mukhani", "Nainital Road", "Bhotia Padav", "Haldwani Bazaar"]

OWNER_NAMES = ["Shiv", "Ganga", "Pahad", "Sunrise", "Kumaon", "Nanda"]
TRADE_NAMES = {
    "plumber": "Plumbing",
    "electrician": "Electrical",
    "painter": "Painting",
    "carpenter": "Carpentry",
    "mechanic": "Auto Care",
    "labour-helper": "Labour Support",
    "cleaning-services": "Cleaning",
    "home-services": "Home Care",
    "ac-appliance-repair": "AC Repair",
    "welding": "Welding",
    "construction-worker": "Construction",
    "other-services": "Multi Services",
}

ADMIN = {"phone": "+919000000001", "name": "SewaSetu Admin", "password_env": "SEED_ADMIN_PASSWORD", "default": "Admin@12345"}
CUSTOMER = {"phone": "+919000000002", "name": "Test Customer", "password_env": "SEED_CUSTOMER_PASSWORD", "default": "Customer@123"}


def seed_categories(db: Session) -> dict[str, Service]:
    by_slug = {}
    for name_en, name_hi, icon in CATEGORIES:
        slug = slugify(name_en)
        svc = db.scalar(select(Service).where(Service.slug == slug))
        if svc is None:
            svc = Service(name_en=name_en, name_hi=name_hi, slug=slug, icon=icon, is_active=True)
            db.add(svc)
            db.flush()
        by_slug[slug] = svc
    return by_slug


def seed_user(db: Session, spec: dict, role: str) -> User:
    user = db.scalar(select(User).where(User.phone == spec["phone"]))
    if user is None:
        password = os.getenv(spec["password_env"], spec["default"])
        user = User(full_name=spec["name"], phone=spec["phone"], password_hash=hash_password(password), role=role, is_active=True)
        db.add(user)
        db.flush()
    return user


def seed_demo_vendors(db: Session, services: dict[str, Service]) -> int:
    """Six demo vendors per category. Vendor i covers areas i, i+1, i+2 (mod 6),
    so every Haldwani area has exactly three providers per category."""
    created = 0
    phone_counter = 9000100000
    for slug, trade in TRADE_NAMES.items():
        for i, owner in enumerate(OWNER_NAMES):
            phone_counter += 1
            phone = f"+91{phone_counter}"
            if db.scalar(select(User).where(User.phone == phone)) is not None:
                continue
            business = f"{owner} {trade} Services"
            user = User(full_name=f"{business} (demo)", phone=phone, password_hash=hash_password("Vendor@123"), role="vendor", is_active=True)
            db.add(user)
            db.flush()
            vendor = Vendor(
                user_id=user.id,
                business_name=business,
                description=f"Demo listing for local testing. Offers {services[slug].name_en.lower()} work.",
                experience_years=2 + i,
                approval_status="approved",
                registration_status="paid",
            )
            db.add(vendor)
            db.flush()
            db.add(VendorService(vendor_id=vendor.id, service_id=services[slug].id))
            for offset in range(3):
                db.add(VendorServiceArea(vendor_id=vendor.id, city="Haldwani", area=HALDWANI_AREAS[(i + offset) % len(HALDWANI_AREAS)]))
            created += 1
    return created


def main():
    Base.metadata.create_all(bind=get_engine())
    SessionLocal = get_session_factory()
    with SessionLocal() as db:
        services = seed_categories(db)
        seed_user(db, ADMIN, "admin")
        seed_user(db, CUSTOMER, "customer")
        created = seed_demo_vendors(db, services)
        db.commit()
    print(f"Seed complete. Categories: {len(services)}. New demo vendors: {created}.")
    print(f"Admin login: {ADMIN['phone']}  (password from {ADMIN['password_env']} or default '{ADMIN['default']}')")
    print(f"Customer login: {CUSTOMER['phone']}  (password from {CUSTOMER['password_env']} or default '{CUSTOMER['default']}')")
    print("Demo vendor logins: phone +919000100001 to +919000100072, password 'Vendor@123'.")


if __name__ == "__main__":
    main()
