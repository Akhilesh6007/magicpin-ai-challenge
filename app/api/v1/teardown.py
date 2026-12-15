"""Optional local cleanup route; not part of the official five-endpoint surface."""
from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.post('/teardown', responses={501: {'description': 'Not implemented'}})
def teardown() -> None:
    raise HTTPException(status_code=501, detail='Phase 1: cleanup is not implemented')
