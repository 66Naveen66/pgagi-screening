"""Role persistence."""
from sqlalchemy import select

from app.db.models.role import Role
from app.repositories.base import BaseRepository


class RoleRepository(BaseRepository[Role]):
    model = Role

    async def get_by_slug(self, slug: str) -> Role | None:
        result = await self.session.execute(select(Role).where(Role.slug == slug))
        return result.scalar_one_or_none()

    async def list_active(self) -> list[Role]:
        result = await self.session.execute(
            select(Role).where(Role.is_active.is_(True)).order_by(Role.name)
        )
        return list(result.scalars().all())
