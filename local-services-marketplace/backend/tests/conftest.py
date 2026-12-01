"""Test setup: a separate PostgreSQL database, reset once per test session, seeded with the demo data."""
import itertools
import os

# Tests drop and recreate the public schema, so they ALWAYS use a separate test database.
# Set TEST_DATABASE_URL to override (for example on Windows, point it at local_services_test).
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://app_user:change_me@localhost:5432/local_services_test",
)
os.environ["PAYMENT_MODE"] = "test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database.base import Base  # noqa: E402
from app.database.connection import get_engine, get_session_factory, init_engine  # noqa: E402
from app.main import app  # noqa: E402
import seed  # noqa: E402

_counter = itertools.count(1)


@pytest.fixture(scope="session", autouse=True)
def database():
    engine = init_engine(os.environ["DATABASE_URL"])
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    Base.metadata.create_all(bind=engine)
    with get_session_factory()() as db:
        services = seed.seed_categories(db)
        seed.seed_user(db, seed.ADMIN, "admin")
        seed.seed_user(db, seed.CUSTOMER, "customer")
        seed.seed_demo_vendors(db, services)
        db.commit()
    yield engine


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def unique_phone() -> str:
    return f"+9180000{next(_counter):05d}"


def register(client, role="customer", name="Test User"):
    phone = unique_phone()
    r = client.post(
        "/api/auth/register",
        json={"full_name": name, "phone": phone, "password": "Secret@123", "role": role},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    return {"token": body["access_token"], "user": body["user"], "phone": phone}


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def admin_token(client) -> str:
    r = client.post("/api/auth/login", json={"phone": seed.ADMIN["phone"], "password": seed.ADMIN["default"]})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def service_id(client, slug: str) -> int:
    return next(s["id"] for s in client.get("/api/services").json() if s["slug"] == slug)
