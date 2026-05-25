from fastapi import APIRouter

from app.api.v1.endpoints import admin_complaints, admin_attachments, auth, complaints, guest, guest_attachments, lookups



api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(guest.router)
api_router.include_router(guest_attachments.router)
api_router.include_router(complaints.router, tags=["complaints"])
api_router.include_router(lookups.router, tags=["lookups"])
api_router.include_router(admin_complaints.router, tags=["admin"])
api_router.include_router(admin_attachments.router, tags=["admin"])
