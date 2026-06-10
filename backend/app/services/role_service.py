"""Role management: list/lookup roles and seed (upsert) the defaults.

Each active role maps to its own ChromaDB collection holding that role's corpus
(one or more provided textbooks). ``ensure_defaults`` is an idempotent upsert, so
toggling a role active or changing its metadata takes effect on next startup.
"""
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.db.models.role import Role
from app.repositories.role_repo import RoleRepository

logger = get_logger(__name__)

DEFAULT_ROLES = [
    {
        "slug": "ai-ml-engineer",
        "name": "AI/ML Engineer",
        "description": "ML theory and applied machine learning (Mitchell, Burkov, ML for Beginners).",
        "collection_name": "role_ai_ml_engineer",
        "is_active": True,
        "config": {"emphasis": ["machine learning", "model evaluation", "algorithms", "deep learning"]},
    },
    {
        "slug": "data-scientist",
        "name": "Data Scientist",
        "description": "Applied data science and ML algorithms (Intro to ML with Python, Brownlee).",
        "collection_name": "role_data_scientist",
        "is_active": True,
        "config": {"emphasis": ["feature engineering", "model selection", "data analysis", "statistics"]},
    },
    {
        "slug": "ml-research",
        "name": "ML Research (Advanced)",
        "description": "Theoretical and advanced ML (Bishop PRML, AI/ML/Deep Learning).",
        "collection_name": "role_ml_research",
        "is_active": True,
        "config": {"emphasis": ["probabilistic models", "bayesian methods", "optimization", "deep learning theory"]},
    },
    {
        "slug": "backend-engineer",
        "name": "Backend Engineer",
        "description": "Backend systems and API design. (No corpus provided — coming soon.)",
        "collection_name": "role_backend_engineer",
        "is_active": False,
    },
]

_SYNCED_FIELDS = ("name", "description", "collection_name", "is_active", "config")


class RoleService:
    def __init__(self, repo: RoleRepository) -> None:
        self.repo = repo

    async def list_roles(self) -> list[Role]:
        return await self.repo.list_active()

    async def get_by_slug(self, slug: str) -> Role:
        role = await self.repo.get_by_slug(slug)
        if role is None:
            raise NotFoundError(f"Role '{slug}' not found.")
        return role

    async def ensure_defaults(self) -> None:
        """Idempotently seed/upsert the default roles (safe on every startup)."""
        changed = 0
        for data in DEFAULT_ROLES:
            role = await self.repo.get_by_slug(data["slug"])
            if role is None:
                self.repo.add(Role(**data))
                changed += 1
                continue
            for field in _SYNCED_FIELDS:
                if field in data and getattr(role, field) != data[field]:
                    setattr(role, field, data[field])
                    changed += 1
        if changed:
            await self.repo.flush()
            logger.info("Seeded/updated default roles (%d field changes)", changed)
