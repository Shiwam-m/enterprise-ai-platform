from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.core.config import settings
from app.modules.crawler.cleaners.bank_cleaner import clean_markdown as clean_bank
from app.modules.crawler.cleaners.news_cleaner import clean_markdown as clean_news
from app.modules.crawler.storage.markdown_storage import save_markdown
from app.modules.crawler.utils.file_utils import get_safe_filename
from app.modules.crawler.utils.text_utils import remove_duplicate_lines


class TestCrawlerModule(unittest.TestCase):
    def test_safe_filename_and_dedup(self) -> None:
        self.assertEqual(get_safe_filename("https://www.icici.bank.in/"), "homepage.md")
        self.assertEqual(
            get_safe_filename("https://www.icici.bank.in/personal-banking/loans/home-loan"),
            "personal-banking_loans_home-loan.md",
        )
        deduped = remove_duplicate_lines("Line A\n\nLine A\nLine B\n")
        self.assertEqual(deduped, "Line A\nLine B")

    def test_bank_and_news_cleaners(self) -> None:
        raw_bank = (
            "Nav Item\n"
            "# Home Loan Rates\n"
            "Personal\n"
            "![img](/banner.png)\n"
            "Apply now Competitive rates starting at 8.75% per annum.\n"
            "Apply now Competitive rates starting at 8.75% per annum.\n"
            "© ICICI Bank\nFooter text"
        )
        cleaned_bank = clean_bank(raw_bank)
        self.assertIn("# Home Loan Rates", cleaned_bank)
        self.assertEqual(cleaned_bank.count("Competitive rates starting at 8.75% per annum."), 1)
        self.assertNotIn("Footer text", cleaned_bank)
        self.assertNotIn("banner.png", cleaned_bank)

        raw_news = (
            "Menu\n"
            "# Market Update\n"
            "Sensex rose 300 points today.\n"
            "WhatsApp\n"
            "Sponsored links\n"
            "Related News\n"
            "Ignore this tail"
        )
        cleaned_news = clean_news(raw_news)
        self.assertIn("# Market Update", cleaned_news)
        self.assertIn("Sensex rose 300 points today.", cleaned_news)
        self.assertNotIn("WhatsApp", cleaned_news)
        self.assertNotIn("Ignore this tail", cleaned_news)

    def test_save_markdown_writes_url_prefixed_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            with patch.object(settings, "DATA_DIR", Path(tmp_dir)):
                save_markdown("banks", "ICICI Bank", "https://www.icici.bank.in/loans", "Loan details")
                expected = Path(tmp_dir) / "banks" / "ICICI_Bank" / "loans.md"
                self.assertTrue(expected.exists())
                content = expected.read_text(encoding="utf-8")
                self.assertTrue(content.startswith("URL: https://www.icici.bank.in/loans\n\n"))
                self.assertIn("Loan details", content)


if __name__ == "__main__":
    unittest.main()
