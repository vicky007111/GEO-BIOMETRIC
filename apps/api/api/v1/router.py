"""
API v1 Router - aggregates all endpoint routers.
"""
from fastapi import APIRouter

from api.v1.endpoints import liveness

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(liveness.router)

# Future endpoints:
# api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
# api_router.include_router(users.router, prefix="/users", tags=["users"])
# api_router.include_router(organizations.router, prefix="/organizations", tags=["organizations"])
# api_router.include_router(attendance.router, prefix="/attendance", tags=["attendance"])
# api_router.include_router(admin.router, prefix="/admin", tags=["admin"])