import uuid
from datetime import date as date_type, datetime

from sqlalchemy import JSON, Date, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import AvailabilityStatus


class PlayerAvailability(Base):
    __tablename__ = "player_availabilities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    user_name: Mapped[str] = mapped_column(String(255), nullable=False)
    sport: Mapped[str] = mapped_column(String(50), nullable=False)
    zones: Mapped[list] = mapped_column(JSON, default=list)
    date: Mapped[date_type] = mapped_column(Date, nullable=False)
    start_time_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time_minute: Mapped[int] = mapped_column(Integer, nullable=False)
    duration: Mapped[int] = mapped_column(Integer, nullable=False)
    game_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[AvailabilityStatus] = mapped_column(
        Enum(AvailabilityStatus, native_enum=False), default=AvailabilityStatus.waiting
    )
    match_group_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("match_groups.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
