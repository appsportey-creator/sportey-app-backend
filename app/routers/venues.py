from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_organizer
from app.models.booking import BookingRequest
from app.models.user import User
from app.models.venue import Venue
from app.schemas.booking import BookingOut
from app.schemas.venue import TimeSlotOut, VenueOut
from app.services import slots as slot_service

router = APIRouter(prefix="/venues", tags=["venues"])


def _get_venue_or_404(db: Session, venue_id: str) -> Venue:
    venue = db.get(Venue, venue_id)
    if venue is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Venue not found")
    return venue


@router.get("", response_model=list[VenueOut])
def list_venues(
    sport: str | None = Query(default=None),
    city: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Venue).filter(Venue.is_active.is_(True))
    venues = query.all()
    if sport:
        venues = [v for v in venues if sport in v.sports_offered]
    if city:
        venues = [v for v in venues if v.city.lower() == city.lower()]
    return venues


@router.get("/{venue_id}", response_model=VenueOut)
def get_venue(venue_id: str, db: Session = Depends(get_db)):
    return _get_venue_or_404(db, venue_id)


@router.get("/{venue_id}/slots", response_model=list[TimeSlotOut])
def get_venue_slots(
    venue_id: str,
    slot_date: date_type = Query(alias="date"),
    sport: str = Query(),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    venue = _get_venue_or_404(db, venue_id)
    return slot_service.get_available_slots(db, venue, slot_date, sport)


@router.post("/{venue_id}/slots/{slot_id}/toggle-block", response_model=TimeSlotOut)
def toggle_slot_block(
    venue_id: str,
    slot_id: str,
    slot_date: date_type = Query(alias="date"),
    sport: str = Query(),
    db: Session = Depends(get_db),
    organizer: User = Depends(require_organizer),
):
    venue = _get_venue_or_404(db, venue_id)
    if organizer.venue_id != venue.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not manage this venue")

    slot_service.toggle_slot_block(db, venue_id, slot_id)
    updated_slots = slot_service.get_available_slots(db, venue, slot_date, sport)
    match = next((s for s in updated_slots if s.id == slot_id), None)
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found for that date/sport")
    return match


@router.get("/{venue_id}/bookings", response_model=list[BookingOut])
def get_venue_bookings(
    venue_id: str,
    db: Session = Depends(get_db),
    organizer: User = Depends(require_organizer),
):
    venue = _get_venue_or_404(db, venue_id)
    if organizer.venue_id != venue.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not manage this venue")

    return (
        db.query(BookingRequest)
        .filter(BookingRequest.venue_id == venue_id)
        .order_by(BookingRequest.created_at.desc())
        .all()
    )
