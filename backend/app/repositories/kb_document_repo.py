"""Knowledge-base document persistence."""
import uuid

from sqlalchemy import select

from app.db.models.knowledge_base_document import KnowledgeBaseDocument
from app.repositories.base import BaseRepository


class KnowledgeBaseDocumentRepository(BaseRepository[KnowledgeBaseDocument]):
    model = KnowledgeBaseDocument

    async def get_by_checksum(self, checksum: str) -> KnowledgeBaseDocument | None:
        result = await self.session.execute(
            select(KnowledgeBaseDocument).where(KnowledgeBaseDocument.checksum == checksum)
        )
        return result.scalar_one_or_none()

    async def list_for_role(self, role_id: uuid.UUID) -> list[KnowledgeBaseDocument]:
        result = await self.session.execute(
            select(KnowledgeBaseDocument).where(KnowledgeBaseDocument.role_id == role_id)
        )
        return list(result.scalars().all())
