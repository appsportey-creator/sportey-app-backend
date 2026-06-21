"""
Seeds the database with the same demo data the Flutter app ships with
locally: 5 Toronto venues, the two demo accounts (player@demo.com /
organizer@demo.com), and 8 mock players sitting in the matching queue
so a fresh "Find a Game" submission can match instantly.

Usage:
    python -m app.seed            # seed only if the DB is empty
    python -m app.seed --reset    # wipe and reseed (refreshes the
                                   # "tomorrow" / "next Saturday" demo dates)
"""

import logging
import sys
from datetime import date, timedelta

from app.database import Base, SessionLocal, engine
from app.models.availability import PlayerAvailability
from app.models.blocked_slot import BlockedSlot
from app.models.booking import BookingRequest
from app.models.enums import LocationZone, UserType
from app.models.match_group import MatchGroup
from app.models.notification import Notification
from app.models.user import User
from app.models.venue import Venue
from app.services.security import hash_password

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DEMO_PASSWORD = "demo1234"


def _next_weekday(target_weekday: int) -> date:
    d = date.today() + timedelta(days=1)
    while d.weekday() != target_weekday:
        d += timedelta(days=1)
    return d


def _build_venues() -> list[Venue]:
    return [
        Venue(
            name="Downtown Athletics Hub",
            address="123 King St W",
            city="Toronto",
            state="ON",
            zip_code="M5H 1A1",
            phone="416-555-0101",
            description="Premier sports facility in the heart of downtown Toronto",
            sports_offered=["Badminton", "Tennis", "Basketball"],
            total_courts=6,
            location_zone=LocationZone.downtown,
            operating_hours={
                "monday": {"open": "06:00", "close": "22:00"},
                "tuesday": {"open": "06:00", "close": "22:00"},
                "wednesday": {"open": "06:00", "close": "22:00"},
                "thursday": {"open": "06:00", "close": "22:00"},
                "friday": {"open": "06:00", "close": "23:00"},
                "saturday": {"open": "07:00", "close": "23:00"},
                "sunday": {"open": "07:00", "close": "21:00"},
            },
            amenities=["Parking", "Showers", "Cafe", "Equipment Rental"],
        ),
        Venue(
            name="North York Sports Centre",
            address="456 Yonge St",
            city="North York",
            state="ON",
            zip_code="M2N 5M1",
            phone="416-555-0102",
            description="Modern sports complex serving North York communities",
            sports_offered=["Badminton", "Volleyball", "Tennis"],
            total_courts=5,
            location_zone=LocationZone.northYork,
            operating_hours={
                "monday": {"open": "07:00", "close": "21:00"},
                "tuesday": {"open": "07:00", "close": "21:00"},
                "wednesday": {"open": "07:00", "close": "21:00"},
                "thursday": {"open": "07:00", "close": "21:00"},
                "friday": {"open": "07:00", "close": "22:00"},
                "saturday": {"open": "08:00", "close": "22:00"},
                "sunday": {"open": "08:00", "close": "20:00"},
            },
            amenities=["Parking", "Showers", "Snack Bar"],
        ),
        Venue(
            name="Scarborough Racquet Club",
            address="789 Kingston Rd",
            city="Scarborough",
            state="ON",
            zip_code="M1K 1P4",
            phone="416-555-0103",
            description="Scarborough's favourite racquet sports destination",
            sports_offered=["Badminton", "Tennis", "Squash"],
            total_courts=8,
            location_zone=LocationZone.scarborough,
            operating_hours={
                "monday": {"open": "06:00", "close": "22:00"},
                "tuesday": {"open": "06:00", "close": "22:00"},
                "wednesday": {"open": "06:00", "close": "22:00"},
                "thursday": {"open": "06:00", "close": "22:00"},
                "friday": {"open": "06:00", "close": "22:00"},
                "saturday": {"open": "07:00", "close": "22:00"},
                "sunday": {"open": "07:00", "close": "20:00"},
            },
            amenities=["Parking", "Showers", "Pro Shop", "Equipment Rental"],
        ),
        Venue(
            name="Etobicoke Community Sports",
            address="321 The Queensway",
            city="Etobicoke",
            state="ON",
            zip_code="M8Y 1J2",
            phone="416-555-0104",
            description="Community-run sports facility in Etobicoke",
            sports_offered=["Basketball", "Volleyball", "Badminton"],
            total_courts=4,
            location_zone=LocationZone.etobicoke,
            operating_hours={
                "monday": {"open": "08:00", "close": "21:00"},
                "tuesday": {"open": "08:00", "close": "21:00"},
                "wednesday": {"open": "08:00", "close": "21:00"},
                "thursday": {"open": "08:00", "close": "21:00"},
                "friday": {"open": "08:00", "close": "22:00"},
                "saturday": {"open": "09:00", "close": "21:00"},
                "sunday": {"open": "09:00", "close": "19:00"},
            },
            amenities=["Parking", "Water Fountains", "Locker Rooms"],
        ),
        Venue(
            name="Markham Athletic Complex",
            address="555 Hwy 7 E",
            city="Markham",
            state="ON",
            zip_code="L3R 0M5",
            phone="905-555-0105",
            description="State-of-the-art sports complex in Markham",
            sports_offered=["Badminton", "Tennis", "Volleyball", "Squash"],
            total_courts=10,
            location_zone=LocationZone.markham,
            operating_hours={
                "monday": {"open": "06:00", "close": "23:00"},
                "tuesday": {"open": "06:00", "close": "23:00"},
                "wednesday": {"open": "06:00", "close": "23:00"},
                "thursday": {"open": "06:00", "close": "23:00"},
                "friday": {"open": "06:00", "close": "23:00"},
                "saturday": {"open": "07:00", "close": "23:00"},
                "sunday": {"open": "07:00", "close": "22:00"},
            },
            amenities=["Parking", "Showers", "Cafe", "Equipment Rental", "Pro Shop"],
        ),
    ]


def seed(reset: bool = False) -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if reset:
            # Children-first, to satisfy FK constraints.
            for model in (
                Notification,
                BlockedSlot,
                BookingRequest,
                PlayerAvailability,
                MatchGroup,
                User,
                Venue,
            ):
                db.query(model).delete(synchronize_session=False)
            db.commit()
        elif db.query(Venue).first():
            logger.info("Database already seeded, skipping (use --reset to refresh).")
            return

        venues = _build_venues()
        db.add_all(venues)
        db.flush()
        downtown = next(v for v in venues if v.name == "Downtown Athletics Hub")

        demo_player = User(
            email="player@demo.com",
            password_hash=hash_password(DEMO_PASSWORD),
            name="Demo Player",
            phone="555-1234",
            user_type=UserType.player,
            skill_level="Intermediate",
            preferred_sports=["Badminton", "Tennis"],
        )
        demo_organizer = User(
            email="organizer@demo.com",
            password_hash=hash_password(DEMO_PASSWORD),
            name="Demo Organizer",
            phone="555-5678",
            user_type=UserType.organizer,
            organization_name="Downtown Sports Complex",
            venue_id=downtown.id,
        )
        db.add_all([demo_player, demo_organizer])

        mock_player_names = [
            "Alex Chen", "Sarah Kim", "David Patel", "Priya Singh",
            "James Wilson", "Mei Zhang", "Carlos Rivera", "Lisa Thompson",
        ]
        mock_players: dict[str, User] = {}
        for name in mock_player_names:
            email = f"{name.lower().replace(' ', '.')}@demo.sportey.app"
            user = User(
                email=email,
                password_hash=hash_password(DEMO_PASSWORD),
                name=name,
                phone="555-0000",
                user_type=UserType.player,
            )
            db.add(user)
            mock_players[name] = user
        db.flush()

        tomorrow = date.today() + timedelta(days=1)
        next_sat = _next_weekday(5)
        next_sun = _next_weekday(6)

        def avail(name: str, sport: str, zones: list[LocationZone], when: date,
                   hour: int, duration: int, game_size: int) -> PlayerAvailability:
            return PlayerAvailability(
                user_id=mock_players[name].id,
                user_name=name,
                sport=sport,
                zones=[z.value for z in zones],
                date=when,
                start_time_hour=hour,
                start_time_minute=0,
                duration=duration,
                game_size=game_size,
            )

        db.add_all([
            avail("Alex Chen", "Badminton", [LocationZone.downtown, LocationZone.northYork], tomorrow, 14, 1, 2),
            avail("Sarah Kim", "Badminton", [LocationZone.scarborough, LocationZone.markham], next_sat, 10, 2, 4),
            avail("David Patel", "Badminton", [LocationZone.scarborough, LocationZone.eastYork], next_sat, 10, 2, 4),
            avail("Priya Singh", "Badminton", [LocationZone.scarborough], next_sat, 10, 2, 4),
            avail("James Wilson", "Tennis", [LocationZone.northYork, LocationZone.downtown], tomorrow, 17, 1, 2),
            avail("Mei Zhang", "Volleyball", [LocationZone.etobicoke, LocationZone.mississauga], next_sun, 11, 2, 4),
            avail("Carlos Rivera", "Volleyball", [LocationZone.etobicoke], next_sun, 11, 2, 4),
            avail("Lisa Thompson", "Volleyball", [LocationZone.etobicoke, LocationZone.brampton], next_sun, 11, 2, 4),
        ])

        db.commit()
        logger.info("Seed complete: %d venues, 2 demo accounts, 8 mock waiting players.", len(venues))
    finally:
        db.close()


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)
