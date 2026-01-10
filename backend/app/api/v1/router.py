"""
API Router for version 1 endpoints
"""
from fastapi import APIRouter

from app.api.v1.endpoints import ingest
# from app.api.v1.endpoints import query  # TODO: Implement query endpoints in Phase 3

# Create the main API router
api_router = APIRouter()

# Include endpoint routers
api_router.include_router(
    ingest.router,
    prefix="/ingest",
    tags=["ingestion"]
)

# api_router.include_router(
#     query.router,
#     prefix="/query",
#     tags=["query"]
# )