"""Official bot identity metadata endpoint."""
from fastapi import APIRouter

from app.dependencies import get_settings
from app.schemas.metadata import MetadataResponse

router = APIRouter()


@router.get('/metadata', response_model=MetadataResponse)
def metadata() -> MetadataResponse:
    settings = get_settings()
    members = [item.strip() for item in settings.team_members.replace(';', ',').split(',') if item.strip()]
    return MetadataResponse(
        team_name=settings.team_name,
        team_members=members,
        model=settings.llm_model or settings.llm_provider,
        approach='SQLite four-context retrieval with grounded composition and ranked conversation routing',
        contact_email=settings.contact_email,
        version=settings.app_version,
        submitted_at=settings.submitted_at,
    )
