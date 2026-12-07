from crawl4ai import CacheMode, CrawlerRunConfig
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator


def get_bank_run_config():
    prune_filter = PruningContentFilter(threshold=0.45)
    md_generator = DefaultMarkdownGenerator(content_filter=prune_filter)

    return CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        markdown_generator=md_generator,
        excluded_selector="header, footer, .footer__top-wrap, .footer__logo, .footer__country, nav, .megamenu, .navtopbar, .international-site, .login-panel, .hamburger-menu, .breadcrumb, .logo, .cookie-banner, .accessibility-menu, #header",
        remove_overlay_elements=True,
    )


def get_news_run_config():
    prune_filter = PruningContentFilter(threshold=0.45)
    md_generator = DefaultMarkdownGenerator(content_filter=prune_filter)

    return CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        markdown_generator=md_generator,
        remove_overlay_elements=True,
    )
