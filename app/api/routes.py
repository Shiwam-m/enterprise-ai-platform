from fastapi import APIRouter

from app.api.health import router as health_router
from app.modules.rag.api import router as rag_router
from app.modules.crawler.api import router as crawler_router
from app.modules.image_generation.api import router as image_router
from app.modules.prompt_generation.api import router as prompt_router

router = APIRouter()
router.include_router(health_router)

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(rag_router)
v1_router.include_router(crawler_router)
v1_router.include_router(image_router)
v1_router.include_router(prompt_router)

router.include_router(v1_router)