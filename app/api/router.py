"""Versioned API assembly."""
from fastapi import APIRouter
from app.api.v1 import context, health, metadata, reply, teardown, tick

router = APIRouter(prefix='/v1')
for module in (context, tick, reply, health, metadata, teardown):
    router.include_router(module.router)
