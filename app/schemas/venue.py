from datetime import date, datetime

from app.models.enums import LocationZone
from app.schemas.base import CamelModel


class VenueOut(CamelModel):
    id: str
    name: str
    address: str
    city: str
    state: str
    zip_code: str
    phone: str
    description: str | None = None
    sports_offered: list[str] = []
    total_courts: int
    operating_hours: dict
    rating: float
    total_reviews: int
    amenities: list[str] = []
    is_active: bool
    created_at: datetime
    location_zone: LocationZone
    price_per_hour: float


class TimeSlotOut(CamelModel):
    id: str
    date: date
    start_hour: int
    start_minute: int
    end_hour: int
    end_minute: int
    sport_type: str
    court_number: int
    is_booked: bool
    booked_by: str | None = None
    is_blocked: bool
    price_per_hour: float
