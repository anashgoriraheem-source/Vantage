"""Central v1 router registration."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    data,
    health,
    instruments,
    intelligence,
    market,
    quantitative,
    system,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(system.router)
api_router.include_router(instruments.router)
api_router.include_router(market.router)
api_router.include_router(data.router)
api_router.include_router(intelligence.router)
api_router.include_router(quantitative.router)
