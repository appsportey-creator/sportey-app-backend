"""
Player-matching algorithm. Ported from the Flutter app's MatchingService
(lib/services/matching_service.dart): players match when they share a
sport, game size, calendar day, at least one location zone, and an
overlapping time window.
"""

from app.models.availability import PlayerAvailability
from app.models.booking import BookingRequest
from app.models.enums import AvailabilityStatus, BookingStatus, MatchGroupStatus
from app.models.match_group import MatchGroup
from app.models.notification import Notification
from app.models.venue import Venue
from app.models.enums import LOCATION_ZONE_DISPLAY_NAMES, LocationZone, NotificationType
from sqlalchemy.orm import Session


def _zones_overlap(a: list[str], b: list[str]) -> bool:
    return any(zone in b for zone in a)


def _times_overlap(
    start1: tuple[int, int], duration1: int, start2: tuple[int, int], duration2: int
) -> bool:
    s1 = start1[0] * 60 + start1[1]
    e1 = s1 + duration1 * 60
    s2 = start2[0] * 60 + start2[1]
    e2 = s2 + duration2 * 60
    return s1 < e2 and s2 < e1


def _pick_common_zone(zone_lists: list[list[str]]) -> str:
    for zone in zone_lists[0]:
        if all(zone in zones for zones in zone_lists):
            return zone
    return zone_lists[0][0]


def _latest_start(starts: list[tuple[int, int]]) -> tuple[int, int]:
    max_minutes = max(h * 60 + m for h, m in starts)
    return max_minutes // 60, max_minutes % 60


def find_venue_by_zone_and_sport(db: Session, zone: str, sport: str) -> Venue | None:
    venues = db.query(Venue).filter(Venue.is_active.is_(True)).all()
    for v in venues:
        if v.location_zone.value == zone and sport in v.sports_offered:
            return v
    for v in venues:
        if sport in v.sports_offered:
            return v
    return None


def try_match(db: Session, submitted: PlayerAvailability) -> MatchGroup | None:
    needed = submitted.game_size - 1

    candidates = (
        db.query(PlayerAvailability)
        .filter(
            PlayerAvailability.id != submitted.id,
            PlayerAvailability.status == AvailabilityStatus.waiting,
            PlayerAvailability.user_id != submitted.user_id,
            PlayerAvailability.sport == submitted.sport,
            PlayerAvailability.game_size == submitted.game_size,
            PlayerAvailability.date == submitted.date,
        )
        .order_by(PlayerAvailability.created_at.asc())
        .all()
    )
    candidates = [
        c
        for c in candidates
        if _zones_overlap(c.zones, submitted.zones)
        and _times_overlap(
            (c.start_time_hour, c.start_time_minute),
            c.duration,
            (submitted.start_time_hour, submitted.start_time_minute),
            submitted.duration,
        )
    ]

    if len(candidates) < needed:
        return None

    group = [submitted, *candidates[:needed]]
    common_zone = _pick_common_zone([p.zones for p in group])
    meet_hour, meet_minute = _latest_start([(p.start_time_hour, p.start_time_minute) for p in group])
    venue = find_venue_by_zone_and_sport(db, common_zone, submitted.sport)

    match_group = MatchGroup(
        player_ids=[p.user_id for p in group],
        player_names=[p.user_name for p in group],
        sport=submitted.sport,
        zone=LocationZone(common_zone),
        date=submitted.date,
        time_hour=meet_hour,
        time_minute=meet_minute,
        duration=submitted.duration,
        game_size=submitted.game_size,
        status=MatchGroupStatus.bookingPending,
        venue_name=venue.name if venue else None,
    )
    db.add(match_group)
    db.flush()

    for player in group:
        player.status = AvailabilityStatus.matched
        player.match_group_id = match_group.id

    if venue is not None:
        booking = BookingRequest(
            user_id=submitted.user_id,
            user_name=", ".join(p.user_name for p in group),
            user_phone="Group Booking",
            venue_id=venue.id,
            venue_name=venue.name,
            venue_location=f"{venue.address}, {venue.city}",
            date=submitted.date,
            time_slot_hour=meet_hour,
            time_slot_minute=meet_minute,
            duration=submitted.duration,
            sport_type=submitted.sport,
            number_of_players=submitted.game_size,
            notes=f"Auto-matched group booking — {submitted.game_size} players",
            status=BookingStatus.pending,
            match_group_id=match_group.id,
        )
        db.add(booking)
        db.flush()
        match_group.booking_request_id = booking.id

    zone_display = LOCATION_ZONE_DISPLAY_NAMES[LocationZone(common_zone)]
    for player in group:
        db.add(
            Notification(
                user_id=player.user_id,
                type=NotificationType.matchFound,
                title="Players matched!",
                body=f"We found a {submitted.sport} group in {zone_display}. "
                "Waiting for the venue to confirm your booking.",
            )
        )

    db.commit()
    db.refresh(match_group)
    return match_group


def confirm_match_group_for_booking(db: Session, booking: BookingRequest) -> MatchGroup | None:
    if booking.match_group_id is None:
        return None

    match_group = db.get(MatchGroup, booking.match_group_id)
    if match_group is None:
        return None

    match_group.status = MatchGroupStatus.confirmed
    date_str = booking.date.strftime("%d/%m/%Y")
    time_str = f"{booking.time_slot_hour}:{booking.time_slot_minute:02d}"
    for player_id in match_group.player_ids:
        db.add(
            Notification(
                user_id=player_id,
                type=NotificationType.gameConfirmed,
                title="Game confirmed!",
                body=f"Your game at {booking.venue_name} on {date_str} at {time_str} is locked in.",
            )
        )

    db.commit()
    db.refresh(match_group)
    return match_group
