"""
Central configuration for the scraper.

Edit USER_AGENT below to point at your own GitHub repo before you run
this against the real site (Stage 1 requires an honest, identifying
user-agent).
"""

from pathlib import Path

BASE_URL = "https://books.toscrape.com/"
START_URL = "https://books.toscrape.com/index.html"

# TODO: replace with a link to YOUR repo once it's on GitHub.
USER_AGENT = "FlyRankInternshipA9/1.0 (+https://github.com/MuhammedOzluDev/books-scraper-aibackendweek5)"

REQUEST_TIMEOUT_SECONDS = 10
DELAY_BETWEEN_REQUESTS_SECONDS = 0.6
MAX_CATALOGUE_PAGES = 3
MAX_RETRIES = 1  # retry once on timeout / 5xx, never on 404 or 403

ROOT_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT_DIR / "cache"
OUTPUT_DIR = ROOT_DIR / "output"

BOOKS_JSON_PATH = OUTPUT_DIR / "books.json"
ERRORS_JSON_PATH = OUTPUT_DIR / "errors.json"
RUN_REPORT_PATH = OUTPUT_DIR / "run-report.json"
