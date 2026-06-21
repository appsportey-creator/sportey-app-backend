from datetime import date, datetime

from app.models.enums import BookingStatus
from app.schemas.base import CamelModel


class BookingCreate(CamelModel):
    venue_id: str
    date: date
    time_slot_hour: int
    time_slot_minute: int = 0
    duration: int = 1
    sport_type: str
    number_of_players: int
    notes: str | None = None


class BookingOut(CamelModel):
    id: str
    user_id: str
    user_name: str
    user_phone: str
    venue_id: str
    venue_name: str
    venue_location: str
    date: date
    time_slot_hour: int
    time_slot_minute: int
    duration: int
    sport_type: str
    number_of_players: int
    notes: str | None = None
    status: BookingStatus
    created_at: datetime
    responded_at: datetime | None = None
    match_group_id: str | None = None
