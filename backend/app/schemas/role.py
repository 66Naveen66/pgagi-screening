"""Role DTOs."""
import uuid

from app.schemas.common import ORMModel


class RoleOut(ORMModel):
    id: uuid.UUID
    slug: str
    name: str
    description: str | None = None
    is_active: bool
