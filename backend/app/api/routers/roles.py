"""Role endpoints."""
from fastapi import APIRouter, Depends

from app.api.deps import get_role_service
from app.schemas.role import RoleOut
from app.services.role_service import RoleService

router = APIRouter()


@router.get("", response_model=list[RoleOut])
async def list_roles(service: RoleService = Depends(get_role_service)) -> list[RoleOut]:
    return await service.list_roles()


@router.get("/{slug}", response_model=RoleOut)
async def get_role(slug: str, service: RoleService = Depends(get_role_service)) -> RoleOut:
    return await service.get_by_slug(slug)
