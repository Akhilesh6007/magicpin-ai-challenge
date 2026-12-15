"""Official context-push endpoint with idempotent version replacement."""
from typing import Any
import json

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.dependencies import get_context_repository
from app.repositories.context_repository import ContextRepository
from app.schemas.context import ContextPush

router = APIRouter()


@router.post('/context', response_model=None)
def context(body: dict[str, Any], repository: ContextRepository = Depends(get_context_repository)) -> JSONResponse | dict:
    if len(json.dumps(body, ensure_ascii=False).encode('utf-8')) > 500 * 1024:
        return JSONResponse(status_code=400, content={
            'accepted': False, 'reason': 'payload_too_large', 'details': 'context payload exceeds 500 KB'
        })
    try:
        request = ContextPush.model_validate(body)
    except ValidationError as error:
        first = error.errors()[0]
        reason = 'invalid_scope' if first.get('loc') == ('scope',) else 'invalid_payload'
        return JSONResponse(status_code=400, content={
            'accepted': False, 'reason': reason, 'details': first.get('msg', 'invalid request')
        })
    result = repository.upsert(request.scope, request.context_id, request.version,
                               request.payload, request.delivered_at)
    if result.stale:
        return JSONResponse(status_code=409, content={
            'accepted': False, 'reason': 'stale_version', 'current_version': result.current_version
        })
    return {
        'accepted': True,
        'ack_id': f'ack_{request.scope}_{request.context_id}_v{request.version}',
        'stored_at': result.stored_at,
    }
