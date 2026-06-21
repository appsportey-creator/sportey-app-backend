from datetime import datetime

from pydantic import EmailStr, Field

from app.models.enums import UserType
from app.schemas.base import CamelModel


class UserRegister(CamelModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str
    phone: str
    user_type: UserType
    organization_name: str | None = None
    skill_level: str | None = None


class UserLogin(CamelModel):
    email: EmailStr
    password: str


class UserUpdate(CamelModel):
    name: str | None = None
    phone: str | None = None
    skill_level: str | None = None
    preferred_sports: list[str] | None = None


class UserOut(CamelModel):
    id: str
    email: str
    name: str
    phone: str
    user_type: UserType
    profile_image_url: str | None = None
    created_at: datetime
    last_login: datetime | None = None
    is_active: bool
    skill_level: str | None = None
    preferred_sports: list[str] = []
    favorite_venues: list[str] = []
    organization_name: str | None = None
    venue_id: str | None = None
    business_license: str | None = None


class TokenResponse(CamelModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
