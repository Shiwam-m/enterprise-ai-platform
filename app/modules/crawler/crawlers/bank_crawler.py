import asyncio
import os
from crawl4ai import AsyncWebCrawler
from app.core.config import settings
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.crawler.configs.bank_config import BANKS_TO_CRAWL, INTEREST_KEYWORDS
from app.modules.crawler.cleaners.bank_cleaner import clean_markdown
from app.modules.crawler.utils.file_utils import get_safe_filename
from app.modules.crawler.storage.markdown_storage import save_markdown
from app.modules.crawler.configs.crawler_config import get_bank_run_config

logger = get_logger(__name__)


@traceable(run_type="tool", name="crawl_bank_pages")
async def collect_bank_data():
    run_config = get_bank_run_config()

    async with AsyncWebCrawler(verbose=True) as crawler:
        for bank in BANKS_TO_CRAWL:
            logger.info("Starting collection for %s", bank["name"])

            result = await crawler.arun(url=bank["base_url"])
            if not result.success:
                logger.warning("Failed to reach %s (%s)", bank["name"], bank["base_url"])
                continue

            links_to_visit = []
            for link in result.links.get("internal", []):
                href = link["href"]
                if any(keyword in href.lower() for keyword in INTEREST_KEYWORDS):
                    links_to_visit.append(href)

            unique_links = list(set(links_to_visit))
            logger.info("Found %d relevant pages for %s", len(unique_links), bank["name"])

            base_dir = str(settings.DATA_DIR)
            bank_folder = bank["name"].replace(" ", "_")

            for url in unique_links:
                potential_file = os.path.join(base_dir, "banks", bank_folder, get_safe_filename(url))
                if os.path.exists(potential_file):
                    logger.debug("Skipping %s (already exists)", url)
                    continue

                logger.info("Fetching %s", url)
                try:
                    page_result = await crawler.arun(url=url, config=run_config)
                    if page_result.success:
                        processed_text = clean_markdown(page_result.markdown)
                        save_markdown("banks", bank["name"], url, processed_text)
                except Exception as exc:
                    logger.exception("Error while crawling %s: %s", url, exc)

                await asyncio.sleep(1)


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    asyncio.run(collect_bank_data())
