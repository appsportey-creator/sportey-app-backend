from datetime import date, datetime

from app.models.enums import LocationZone, MatchGroupStatus
from app.schemas.base import CamelModel


class MatchGroupOut(CamelModel):
    id: str
    player_ids: list[str]
    player_names: list[str]
    sport: str
    zone: LocationZone
    date: date
    time_hour: int
    time_minute: int
    duration: int
    game_size: int
    status: MatchGroupStatus
    booking_request_id: str | None = None
    venue_name: str | None = None
    created_at: datetime
