import uuid
from datetime import date as date_type, datetime

from sqlalchemy import JSON, Date, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.enums import LocationZone, MatchGroupStatus


class MatchGroup(Base):
    __tablename__ = "match_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    player_ids: Mapped[list] = mapped_column(JSON, default=list)
    player_names: Mapped[list] = mapped_column(JSON, default=list)
    sport: Mapped[str] = mapped_column(String(50), nullable=False)
    zone: Mapped[LocationZone] = mapped_column(Enum(LocationZone, native_enum=False), nullable=False)
    date: Mapped[date_type] = mapped_column(Date, nullable=False)
    time_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    time_minute: Mapped[int] = mapped_column(Integer, nullable=False)
    duration: Mapped[int] = mapped_column(Integer, nullable=False)
    game_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[MatchGroupStatus] = mapped_column(
        Enum(MatchGroupStatus, native_enum=False), default=MatchGroupStatus.bookingPending
    )
    booking_request_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("booking_requests.id", use_alter=True), nullable=True
    )
    venue_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
