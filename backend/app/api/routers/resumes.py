"""Resume endpoints."""
from fastapi import APIRouter, Depends, File, UploadFile

from app.api.deps import get_resume_service
from app.schemas.resume import ResumeParseResult
from app.services.resume_service import ResumeService

router = APIRouter()


@router.post("/parse", response_model=ResumeParseResult)
async def parse_resume(
    file: UploadFile = File(...),
    service: ResumeService = Depends(get_resume_service),
) -> ResumeParseResult:
    """Parse a resume (PDF or text) and return the extracted profile — a preview
    the frontend can show before the candidate commits to starting an interview."""
    content = await file.read()
    return service.parse(content=content, filename=file.filename)
