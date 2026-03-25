from fastapi import APIRouter

from app.api.review import router as review_router
from app.api.webhook import router as webhook_router

router = APIRouter()
router.include_router(webhook_router)
router.include_router(review_router)
