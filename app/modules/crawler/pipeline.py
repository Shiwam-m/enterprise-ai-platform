import asyncio
from app.modules.crawler.crawlers.news_crawler import collect_news_data
from app.modules.crawler.crawlers.bank_crawler import collect_bank_data


async def run_bank_crawler():
    await collect_bank_data()

async def run_news_crawler():
    await collect_news_data()

async def run_all_crawlers():
    await asyncio.gather(
        collect_bank_data(),
        collect_news_data()
    )


if __name__ == "__main__":
    asyncio.run(run_all_crawlers())
