from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import OrmModel
from app.utils.phone import normalize_phone


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    email: EmailStr | None = None
    password: str = Field(min_length=8, max_length=72, description="Minimum 8 characters.")
    role: Literal["customer", "vendor"] = "customer"

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("full_name")
    @classmethod
    def _name(cls, v: str) -> str:
        return v.strip()


class LoginRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=1, max_length=72)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return normalize_phone(v)


class UserOut(OrmModel):
    id: int
    full_name: str
    phone_masked: str = ""
    email: str | None = None
    role: str
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
