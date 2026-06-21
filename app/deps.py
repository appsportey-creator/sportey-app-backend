from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import UserType
from app.models.user import User
from app.services.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_error

    user_id = decode_access_token(token)
    if user_id is None:
        raise credentials_error

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error

    return user


def require_player(user: User = Depends(get_current_user)) -> User:
    if user.user_type != UserType.player:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Player account required")
    return user


def require_organizer(user: User = Depends(get_current_user)) -> User:
    if user.user_type != UserType.organizer:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Organizer account required")
    return user
