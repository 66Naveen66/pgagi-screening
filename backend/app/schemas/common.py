"""Shared schema building blocks."""
from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    """Base for response DTOs that are serialised from ORM objects.

    ``from_attributes=True`` lets FastAPI build the DTO directly from a
    SQLAlchemy model instance (reading attributes), so endpoints can ``return``
    an ORM object and get a clean, explicit JSON shape — never leaking columns
    the API didn't opt into.
    """

    model_config = ConfigDict(from_attributes=True)
