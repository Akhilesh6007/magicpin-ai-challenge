"""Official liveness response with truthful Phase 1 context counts."""
import time
from fastapi import APIRouter, Depends

from app.dependencies import get_context_repository
from app.repositories.context_repository import ContextRepository

router = APIRouter()
START = time.monotonic()


@router.get('/healthz')
def health(repository: ContextRepository = Depends(get_context_repository)) -> dict:
    return {
        'status': 'ok',
        'uptime_seconds': int(time.monotonic() - START),
        'contexts_loaded': repository.counts(),
        'ready': False,
        'phase': 7,
    }
