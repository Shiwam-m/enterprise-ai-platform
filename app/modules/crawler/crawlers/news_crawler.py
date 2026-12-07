import asyncio
import os
import feedparser
from crawl4ai import AsyncWebCrawler
from app.core.config import settings
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.crawler.configs.news_config import NEWS_SOURCES
from app.modules.crawler.cleaners.news_cleaner import clean_markdown
from app.modules.crawler.storage.markdown_storage import save_markdown
from app.modules.crawler.utils.file_utils import get_safe_filename
from app.modules.crawler.configs.crawler_config import get_news_run_config

logger = get_logger(__name__)


def get_article_urls(rss_url):
    feed = feedparser.parse(rss_url)
    urls = []
    for entry in feed.entries:
        if hasattr(entry, "link"):
            urls.append(entry.link)
    return list(set(urls))


@traceable(run_type="tool", name="crawl_news_feeds")
async def collect_news_data():
    run_config = get_news_run_config()

    async with AsyncWebCrawler(verbose=True) as crawler:
        for source in NEWS_SOURCES:
            logger.info("Starting collection for %s", source["name"])
            article_urls = get_article_urls(source["rss_url"])

            base_dir = str(settings.DATA_DIR)
            source_folder = source["name"].replace(" ", "_")

            for url in article_urls:
                potential_file = os.path.join(base_dir, "news", source_folder, get_safe_filename(url))
                if os.path.exists(potential_file):
                    logger.debug("Skipping %s (already exists)", url)
                    continue

                try:
                    page_result = await crawler.arun(url=url, config=run_config)
                    if page_result.success:
                        cleaned = clean_markdown(page_result.markdown)
                        save_markdown("news", source["name"], url, cleaned)
                except Exception as exc:
                    logger.exception("Error while crawling news %s: %s", url, exc)

                await asyncio.sleep(1)


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    asyncio.run(collect_news_data())
