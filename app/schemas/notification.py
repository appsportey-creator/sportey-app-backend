from datetime import datetime

from app.models.enums import NotificationType
from app.schemas.base import CamelModel


class NotificationOut(CamelModel):
    id: str
    user_id: str
    type: NotificationType
    title: str
    body: str
    is_read: bool
    created_at: datetime
