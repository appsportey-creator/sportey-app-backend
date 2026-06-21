# Sportey API

FastAPI + PostgreSQL backend for the [Sportey](https://github.com/appsportey-creator/sportey-app-frontend)
Flutter app: player authentication, venue/time-slot booking, and the
player-matching engine that pairs people into 2- or 4-player games and
auto-sends the booking request to the venue.

This backend is a 1:1 port of the business logic currently living in the
Flutter app's in-memory mock services (`AuthService`, `BookingService`,
`MatchingService`) — same matching rules, same slot-overlap/blocking rules —
backed by a real Postgres database instead of an in-memory list that resets
on every app restart.

## Stack

- **FastAPI** + **Pydantic v2** (camelCase JSON to match the Dart client's `toJson`/`fromJson`)
- **SQLAlchemy 2.0** ORM
- **PostgreSQL**
- **JWT** bearer auth (`python-jose` + `passlib`/bcrypt)
- **Alembic** wired up for migrations (see [Migrations](#migrations))

## Project layout

```
app/
├── main.py            # FastAPI app, CORS, router registration
├── config.py          # env-driven settings
├── database.py        # SQLAlchemy engine/session
├── deps.py             # auth dependencies (get_current_user, require_player, require_organizer)
├── seed.py             # demo data: 5 venues, 2 demo accounts, 8 mock waiting players
├── models/             # SQLAlchemy ORM models
├── schemas/            # Pydantic request/response models
├── services/
│   ├── security.py     # password hashing + JWT
│   ├── slots.py         # time-slot computation, blocking, range-availability (ported from booking_service.dart)
│   └── matching.py      # player-matching algorithm (ported from matching_service.dart)
└── routers/             # auth, venues, bookings, availability, notifications
```

## Local setup

### Option A — Docker (recommended, no local Python needed)

```bash
docker compose up --build
```

This starts Postgres, seeds demo data, and runs the API on `http://localhost:8000`.

### Option B — local Python

```bash
python -m venv .venv
source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt

cp .env.example .env        # then point DATABASE_URL at your local Postgres

python -m app.seed          # creates tables + demo data
uvicorn app.main:app --reload
```

Interactive API docs: `http://localhost:8000/docs`

### Demo accounts

| Role      | Email              | Password   |
|-----------|--------------------|------------|
| Player    | player@demo.com    | demo1234   |
| Organizer | organizer@demo.com | demo1234   |

The organizer account manages **Downtown Athletics Hub**. Re-run
`python -m app.seed --reset` any time to wipe and reseed — this also
refreshes the mock players' "tomorrow" / "next Saturday" / "next Sunday"
dates so the matching demo keeps working as real time passes.

## API overview

All endpoints (except `/auth/register` and `/auth/login`) require
`Authorization: Bearer <token>`.

| Method | Path                                   | Who        | Purpose |
|--------|-----------------------------------------|------------|---------|
| POST   | `/auth/register`                        | anyone     | Create a player or organizer account |
| POST   | `/auth/login`                            | anyone     | Get a JWT |
| GET    | `/auth/me`                               | any user   | Current profile |
| PATCH  | `/auth/me`                               | any user   | Update profile |
| GET    | `/venues`                                | any user   | List/search venues (`sport`, `city` filters) |
| GET    | `/venues/{id}`                           | any user   | Venue detail |
| GET    | `/venues/{id}/slots?date=&sport=`        | any user   | Hourly slot grid (open/booked/blocked) |
| POST   | `/venues/{id}/slots/{slotId}/toggle-block` | organizer (owner) | Block/unblock a slot |
| GET    | `/venues/{id}/bookings`                  | organizer (owner) | All booking requests for the venue |
| POST   | `/bookings`                              | player     | Book a venue slot directly |
| GET    | `/bookings/me`                           | player     | My booking requests |
| POST   | `/bookings/{id}/approve`                 | organizer (owner) | Approve a request (confirms match group if it's an auto-matched booking) |
| POST   | `/bookings/{id}/reject`                  | organizer (owner) | Reject a request |
| POST   | `/bookings/{id}/cancel`                  | player or organizer | Cancel a request |
| POST   | `/availability`                          | player     | Submit "Find a Game" availability — triggers matching immediately |
| GET    | `/availability/me`                       | player     | My current waiting availability, if any |
| DELETE | `/availability/me`                       | player     | Cancel my waiting availability |
| GET    | `/match-groups/me`                       | player     | My current match group, if any |
| GET    | `/notifications/me`                      | any user   | Match-found / game-confirmed feed |
| POST   | `/notifications/{id}/read`                | any user   | Mark a notification read |

### Matching rules (ported as-is from the Flutter app)

Two or four players are grouped when they share: sport, game size
(2 = singles, 4 = doubles), calendar date, at least one overlapping
location zone, and an overlapping time window. The meeting time is the
latest of the group's start times; the venue is the first active venue
in a shared zone that offers the sport (falling back to any venue
offering the sport). A booking request is then created automatically
and the venue owner approves/rejects it like any other request.

## Migrations

Alembic is wired up (`alembic/env.py` reads `DATABASE_URL` from `app.config`
and targets `Base.metadata`), but no revisions are checked in yet — `app.seed`
calls `Base.metadata.create_all()` directly, which is enough for local/dev use.
Once the schema stabilizes, generate the first real migration with:

```bash
alembic revision --autogenerate -m "init"
alembic upgrade head
```

## Notifications

`Notification` rows are written when a match is found and when a venue
confirms a booking — the Flutter app currently shows these as local
device notifications (`flutter_local_notifications`). Swapping that for
real push would mean polling/`GET /notifications/me` from the client, or
adding device-token storage + FCM/APNs dispatch here later.
