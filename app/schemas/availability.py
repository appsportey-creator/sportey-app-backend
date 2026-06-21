from datetime import date, datetime

from app.models.enums import AvailabilityStatus, LocationZone
from app.schemas.base import CamelModel
from app.schemas.match_group import MatchGroupOut


class AvailabilityCreate(CamelModel):
    sport: str
    zones: list[LocationZone]
    date: date
    start_time_hour: int
    start_time_minute: int = 0
    duration: int = 1
    game_size: int


class AvailabilityOut(CamelModel):
    id: str
    user_id: str
    user_name: str
    sport: str
    zones: list[LocationZone]
    date: date
    start_time_hour: int
    start_time_minute: int
    duration: int
    game_size: int
    status: AvailabilityStatus
    match_group_id: str | None = None
    created_at: datetime


class AvailabilitySubmitResponse(CamelModel):
    availability: AvailabilityOut
    match_group: MatchGroupOut | None = None
