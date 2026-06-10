"""Import every model so they register on ``Base.metadata``.

Importing this package is what makes ``Base.metadata`` complete — used by Alembic
autogenerate and by ``create_all`` in tests. Always import models via this
package (``from app.db.models import Interview``) to guarantee registration order.
"""
from app.db.base import Base
from app.db.models.answer import Answer
from app.db.models.interview import Interview
from app.db.models.knowledge_base_document import KnowledgeBaseDocument
from app.db.models.question import Question
from app.db.models.report import Report
from app.db.models.retrieval_log import RetrievalLog
from app.db.models.role import Role
from app.db.models.user import User

__all__ = [
    "Base",
    "User",
    "Role",
    "Interview",
    "Question",
    "Answer",
    "Report",
    "KnowledgeBaseDocument",
    "RetrievalLog",
]
