from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_player
from app.models.availability import PlayerAvailability
from app.models.enums import AvailabilityStatus
from app.models.match_group import MatchGroup
from app.models.user import User
from app.schemas.availability import AvailabilityCreate, AvailabilityOut, AvailabilitySubmitResponse
from app.schemas.match_group import MatchGroupOut
from app.services import matching as matching_service

router = APIRouter(tags=["matching"])


@router.post("/availability", response_model=AvailabilitySubmitResponse, status_code=201)
def submit_availability(
    payload: AvailabilityCreate,
    player: User = Depends(require_player),
    db: Session = Depends(get_db),
):
    # Cancel any existing waiting entry for this player, same as the Dart MatchingService.
    db.query(PlayerAvailability).filter(
        PlayerAvailability.user_id == player.id,
        PlayerAvailability.status == AvailabilityStatus.waiting,
    ).update({"status": AvailabilityStatus.cancelled}, synchronize_session=False)

    availability = PlayerAvailability(
        user_id=player.id,
        user_name=player.name,
        sport=payload.sport,
        zones=[z.value for z in payload.zones],
        date=payload.date,
        start_time_hour=payload.start_time_hour,
        start_time_minute=payload.start_time_minute,
        duration=payload.duration,
        game_size=payload.game_size,
    )
    db.add(availability)
    db.commit()
    db.refresh(availability)

    match_group = matching_service.try_match(db, availability)
    db.refresh(availability)

    return AvailabilitySubmitResponse(
        availability=AvailabilityOut.model_validate(availability),
        match_group=MatchGroupOut.model_validate(match_group) if match_group else None,
    )


@router.get("/availability/me", response_model=AvailabilityOut | None)
def my_availability(player: User = Depends(require_player), db: Session = Depends(get_db)):
    return (
        db.query(PlayerAvailability)
        .filter(
            PlayerAvailability.user_id == player.id,
            PlayerAvailability.status == AvailabilityStatus.waiting,
        )
        .order_by(PlayerAvailability.created_at.desc())
        .first()
    )


@router.delete("/availability/me", status_code=204)
def cancel_availability(player: User = Depends(require_player), db: Session = Depends(get_db)):
    db.query(PlayerAvailability).filter(
        PlayerAvailability.user_id == player.id,
        PlayerAvailability.status == AvailabilityStatus.waiting,
    ).update({"status": AvailabilityStatus.cancelled}, synchronize_session=False)
    db.commit()


@router.get("/match-groups/me", response_model=MatchGroupOut | None)
def my_match_group(player: User = Depends(require_player), db: Session = Depends(get_db)):
    groups = db.query(MatchGroup).all()
    for group in sorted(groups, key=lambda g: g.created_at, reverse=True):
        if player.id in group.player_ids:
            return group
    return None
