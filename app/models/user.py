import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import UserType


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    user_type: Mapped[UserType] = mapped_column(Enum(UserType, native_enum=False), nullable=False)
    profile_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Player-specific
    skill_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    preferred_sports: Mapped[list] = mapped_column(JSON, default=list)
    favorite_venues: Mapped[list] = mapped_column(JSON, default=list)

    # Organizer-specific
    organization_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    venue_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("venues.id", use_alter=True), nullable=True
    )
    business_license: Mapped[str | None] = mapped_column(String(255), nullable=True)
