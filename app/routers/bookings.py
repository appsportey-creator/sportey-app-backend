from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_organizer, require_player
from app.models.booking import BookingRequest
from app.models.enums import BookingStatus
from app.models.user import User
from app.models.venue import Venue
from app.schemas.booking import BookingCreate, BookingOut
from app.services import matching as matching_service
from app.services import slots as slot_service

router = APIRouter(prefix="/bookings", tags=["bookings"])


def _get_booking_or_404(db: Session, booking_id: str) -> BookingRequest:
    booking = db.get(BookingRequest, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return booking


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    player: User = Depends(require_player),
    db: Session = Depends(get_db),
):
    venue = db.get(Venue, payload.venue_id)
    if venue is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Venue not found")
    if payload.sport_type not in venue.sports_offered:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Venue does not offer that sport")

    available = slot_service.is_range_available(
        db,
        venue,
        payload.date,
        payload.sport_type,
        payload.time_slot_hour,
        payload.time_slot_minute,
        payload.duration,
    )
    if not available:
        raise HTTPException(status.HTTP_409_CONFLICT, "That time slot is no longer available")

    booking = BookingRequest(
        user_id=player.id,
        user_name=player.name,
        user_phone=player.phone,
        venue_id=venue.id,
        venue_name=venue.name,
        venue_location=f"{venue.address}, {venue.city}",
        date=payload.date,
        time_slot_hour=payload.time_slot_hour,
        time_slot_minute=payload.time_slot_minute,
        duration=payload.duration,
        sport_type=payload.sport_type,
        number_of_players=payload.number_of_players,
        notes=payload.notes,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


@router.get("/me", response_model=list[BookingOut])
def my_bookings(player: User = Depends(require_player), db: Session = Depends(get_db)):
    return (
        db.query(BookingRequest)
        .filter(BookingRequest.user_id == player.id)
        .order_by(BookingRequest.created_at.desc())
        .all()
    )


@router.post("/{booking_id}/approve", response_model=BookingOut)
def approve_booking(
    booking_id: str,
    organizer: User = Depends(require_organizer),
    db: Session = Depends(get_db),
):
    booking = _get_booking_or_404(db, booking_id)
    if organizer.venue_id != booking.venue_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not manage this venue")
    if booking.status != BookingStatus.pending:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Booking is not pending")

    booking.status = BookingStatus.approved
    booking.responded_at = datetime.utcnow()
    db.commit()
    db.refresh(booking)

    if booking.match_group_id is not None:
        matching_service.confirm_match_group_for_booking(db, booking)

    return booking


@router.post("/{booking_id}/reject", response_model=BookingOut)
def reject_booking(
    booking_id: str,
    organizer: User = Depends(require_organizer),
    db: Session = Depends(get_db),
):
    booking = _get_booking_or_404(db, booking_id)
    if organizer.venue_id != booking.venue_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not manage this venue")
    if booking.status != BookingStatus.pending:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Booking is not pending")

    booking.status = BookingStatus.rejected
    booking.responded_at = datetime.utcnow()
    db.commit()
    db.refresh(booking)
    return booking


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = _get_booking_or_404(db, booking_id)
    is_owning_player = booking.user_id == current_user.id
    is_owning_organizer = current_user.venue_id == booking.venue_id
    if not (is_owning_player or is_owning_organizer):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your booking to cancel")
    if booking.status not in (BookingStatus.pending, BookingStatus.approved):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Booking cannot be cancelled")

    booking.status = BookingStatus.cancelled
    booking.responded_at = datetime.utcnow()
    db.commit()
    db.refresh(booking)
    return booking
