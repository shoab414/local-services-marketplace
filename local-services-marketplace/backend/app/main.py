"""SewaSetu backend: FastAPI application entry point.

Run locally:  uvicorn app.main:app --reload --port 8000
API docs:     http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.database.base import Base
from app.database.connection import get_engine
from app.models import *  # noqa: F401,F403  (register all tables with metadata)
from app.routes import admin, auth, payments, services, unlocks, vendors


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Local development convenience: create missing tables. Replace with Alembic migrations before production.
    Base.metadata.create_all(bind=get_engine())
    yield


settings = get_settings()
app = FastAPI(
    title=f"{settings.app_name} API",
    version="0.1.0",
    description="Bilingual local-services discovery and contact-unlock marketplace (local development build).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(services.router)
app.include_router(vendors.router)
app.include_router(payments.router)
app.include_router(unlocks.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["system"])
def health():
    db_ok = True
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": "ok" if db_ok else "unreachable", "payment_mode": settings.payment_mode}
