from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    id: str
    actorUserId: str | None = None
    actorEmail: str | None = None
    action: str
    entityType: str
    entityId: str | None = None
    beforeState: Any = None
    afterState: Any = None
    ipAddress: str | None = None
    userAgent: str | None = None
    createdAt: datetime
