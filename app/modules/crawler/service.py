from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.crawler.pipeline import run_all_crawlers, run_bank_crawler, run_news_crawler

logger = get_logger(__name__)


class CrawlerService:
    """Service orchestrating configured bank and news web crawlers."""

    @traceable(run_type="chain", name="crawler_all")
    async def crawl_all(self):
        logger.info("Starting all crawlers")
        await run_all_crawlers()
        return {
            "status": "success",
            "message": "All crawlers completed.",
        }

    @traceable(run_type="chain", name="crawler_banks")
    async def crawl_banks(self):
        logger.info("Starting bank crawler")
        await run_bank_crawler()
        return {
            "status": "success",
            "message": "Bank crawler completed.",
        }

    @traceable(run_type="chain", name="crawler_news")
    async def crawl_news(self):
        logger.info("Starting news crawler")
        await run_news_crawler()
        return {
            "status": "success",
            "message": "News crawler completed.",
        }


crawl_services = CrawlerService()
