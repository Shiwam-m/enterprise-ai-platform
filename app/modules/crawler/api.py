from fastapi import APIRouter
from app.modules.crawler.service import crawl_services

router = APIRouter(prefix="/crawler", tags=["Crawler"])


@router.post("/banks")
async def crawl_banks():
    return await crawl_services.crawl_banks()


@router.post("/news")
async def crawl_news():
    return await crawl_services.crawl_news()


@router.post("/all")
async def crawl_all():
    return await crawl_services.crawl_all()
