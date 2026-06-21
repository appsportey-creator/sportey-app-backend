"""
Time-slot availability logic. Ported from the Flutter app's
BookingService (lib/services/booking_service.dart) so the booking rules
stay identical between the local mock client and this API.
"""

from datetime import date as date_type

from sqlalchemy.orm import Session

from app.models.blocked_slot import BlockedSlot
from app.models.booking import BookingRequest
from app.models.enums import BookingStatus
from app.models.venue import Venue
from app.schemas.venue import TimeSlotOut

DAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _parse_hhmm(value: str) -> tuple[int, int]:
    hour_str, minute_str = value.split(":")
    return int(hour_str), int(minute_str)


def _ranges_overlap(
    start1: tuple[int, int], duration1: int, start2: tuple[int, int], duration2: int
) -> bool:
    s1 = start1[0] * 60 + start1[1]
    e1 = s1 + duration1 * 60
    s2 = start2[0] * 60 + start2[1]
    e2 = s2 + duration2 * 60
    return s1 < e2 and s2 < e1


def slot_id_for(venue_id: str, date: date_type, hour: int) -> str:
    return f"{venue_id}_{date.isoformat()}_{hour}"


def is_slot_blocked(db: Session, venue_id: str, slot_id: str) -> bool:
    return (
        db.query(BlockedSlot)
        .filter(BlockedSlot.venue_id == venue_id, BlockedSlot.slot_id == slot_id)
        .first()
        is not None
    )


def toggle_slot_block(db: Session, venue_id: str, slot_id: str) -> bool:
    """Flip a slot's blocked state. Returns the new state (True = blocked)."""
    existing = (
        db.query(BlockedSlot)
        .filter(BlockedSlot.venue_id == venue_id, BlockedSlot.slot_id == slot_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return False
    db.add(BlockedSlot(venue_id=venue_id, slot_id=slot_id))
    db.commit()
    return True


def _approved_bookings(
    db: Session, venue_id: str, sport_type: str, date: date_type
) -> list[BookingRequest]:
    return (
        db.query(BookingRequest)
        .filter(
            BookingRequest.venue_id == venue_id,
            BookingRequest.sport_type == sport_type,
            BookingRequest.status == BookingStatus.approved,
            BookingRequest.date == date,
        )
        .all()
    )


def get_available_slots(
    db: Session, venue: Venue, date: date_type, sport_type: str
) -> list[TimeSlotOut]:
    day_name = DAY_NAMES[date.weekday()]
    hours = venue.operating_hours.get(day_name)
    if not hours:
        return []

    open_hour, open_minute = _parse_hhmm(hours["open"])
    close_hour, _close_minute = _parse_hhmm(hours["close"])

    approved = _approved_bookings(db, venue.id, sport_type, date)

    slots: list[TimeSlotOut] = []
    hour = open_hour
    while hour < close_hour:
        conflict = next(
            (
                b
                for b in approved
                if _ranges_overlap(
                    (hour, open_minute), 1, (b.time_slot_hour, b.time_slot_minute), b.duration
                )
            ),
            None,
        )
        slot_id = slot_id_for(venue.id, date, hour)
        slots.append(
            TimeSlotOut(
                id=slot_id,
                date=date,
                start_hour=hour,
                start_minute=open_minute,
                end_hour=hour + 1,
                end_minute=open_minute,
                sport_type=sport_type,
                court_number=1,
                is_booked=conflict is not None,
                booked_by=conflict.user_name if conflict else None,
                is_blocked=is_slot_blocked(db, venue.id, slot_id),
                price_per_hour=venue.price_per_hour,
            )
        )
        hour += 1

    return slots


def is_range_available(
    db: Session,
    venue: Venue,
    date: date_type,
    sport_type: str,
    start_hour: int,
    start_minute: int,
    duration: int,
) -> bool:
    day_name = DAY_NAMES[date.weekday()]
    hours = venue.operating_hours.get(day_name)
    if not hours:
        return False

    close_hour, close_minute = _parse_hhmm(hours["close"])
    start_total = start_hour * 60 + start_minute
    end_total = start_total + duration * 60
    if end_total > close_hour * 60 + close_minute:
        return False

    for slot in get_available_slots(db, venue, date, sport_type):
        if not slot.is_booked and not slot.is_blocked:
            continue
        slot_start = slot.start_hour * 60 + slot.start_minute
        slot_end = slot_start + 60
        if slot_start < end_total and start_total < slot_end:
            return False
    return True


def get_booking_for_slot(
    db: Session,
    venue_id: str,
    date: date_type,
    sport_type: str,
    slot_hour: int,
    slot_minute: int,
) -> BookingRequest | None:
    for booking in _approved_bookings(db, venue_id, sport_type, date):
        if _ranges_overlap(
            (slot_hour, slot_minute), 1, (booking.time_slot_hour, booking.time_slot_minute), booking.duration
        ):
            return booking
    return None
