import enum

# NOTE: string values intentionally mirror the Dart enum `.name` serialization
# used by the Flutter app (lib/models/*.dart) so the wire format lines up
# once the app is switched from its local mock services to this API.


class UserType(str, enum.Enum):
    player = "player"
    organizer = "organizer"


class BookingStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"


class AvailabilityStatus(str, enum.Enum):
    waiting = "waiting"
    matched = "matched"
    cancelled = "cancelled"


class MatchGroupStatus(str, enum.Enum):
    bookingPending = "bookingPending"
    confirmed = "confirmed"
    cancelled = "cancelled"


class LocationZone(str, enum.Enum):
    downtown = "downtown"
    northYork = "northYork"
    scarborough = "scarborough"
    etobicoke = "etobicoke"
    eastYork = "eastYork"
    mississauga = "mississauga"
    brampton = "brampton"
    markham = "markham"
    vaughan = "vaughan"


LOCATION_ZONE_DISPLAY_NAMES: dict[LocationZone, str] = {
    LocationZone.downtown: "Downtown",
    LocationZone.northYork: "North York",
    LocationZone.scarborough: "Scarborough",
    LocationZone.etobicoke: "Etobicoke",
    LocationZone.eastYork: "East York",
    LocationZone.mississauga: "Mississauga",
    LocationZone.brampton: "Brampton",
    LocationZone.markham: "Markham",
    LocationZone.vaughan: "Vaughan",
}


class NotificationType(str, enum.Enum):
    matchFound = "matchFound"
    gameConfirmed = "gameConfirmed"
