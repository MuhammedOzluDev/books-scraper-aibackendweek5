"""
The polite scraper — entry point.

Run with:
    python src/main.py

Optional flags:
    --inject-fake-url   add one made-up book URL on purpose, to prove
                         the pipeline survives a broken page (Stage 5
                         checkpoint)
    --no-cache          ignore any existing cache/ files and re-fetch
                         everything (use sparingly — be polite)

Every real network request is: identified (User-Agent), time-limited
(timeout), delayed, and cache-checked before anything else happens.
"""

import argparse
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from pydantic import ValidationError

from book_parser import parse_book_detail
from catalogue import extract_book_links, extract_next_page_url
from config import (
    BOOKS_JSON_PATH,
    CACHE_DIR,
    ERRORS_JSON_PATH,
    MAX_CATALOGUE_PAGES,
    OUTPUT_DIR,
    RUN_REPORT_PATH,
    START_URL,
)
from fetcher import FetchError, FetchStats, fetch
from normalize import price_to_float
from schema import BookRecord


def slug_from_url(url: str) -> str:
    """A filesystem-safe cache filename derived from a book's URL."""
    path = urlparse(url).path.strip("/")
    parts = path.split("/")
    if len(parts) >= 2 and parts[-1] == "index.html":
        return parts[-2]
    return path.replace("/", "_") or "page"


def discover_catalogue(session: requests.Session, stats: FetchStats) -> list[str]:
    """Stage 1 & 2: fetch up to MAX_CATALOGUE_PAGES pages, collect book links."""
    all_links: list[str] = []
    current_url = START_URL
    pages_fetched = 0

    for page_num in range(1, MAX_CATALOGUE_PAGES + 1):
        cache_file = CACHE_DIR / f"catalogue-page-{page_num}.html"
        html = fetch(current_url, cache_file, stats, session)
        pages_fetched += 1

        all_links.extend(extract_book_links(html, current_url))

        if page_num == MAX_CATALOGUE_PAGES:
            break

        next_url = extract_next_page_url(html, current_url)
        if not next_url:
            break
        current_url = next_url

    unique_links = list(dict.fromkeys(all_links))  # de-dupe, keep order
    print(
        f"catalogue_pages={pages_fetched} "
        f"discovered={len(all_links)} unique_urls={len(unique_links)}"
    )
    return unique_links


def collect_raw_records(
    book_urls: list[str], session: requests.Session, stats: FetchStats
) -> list[dict]:
    """Stage 3: visit every book URL, return the raw records that succeeded."""
    raw_records = []
    source_page = START_URL  # good enough provenance for this assignment's scope

    for url in book_urls:
        cache_file = CACHE_DIR / f"book-{slug_from_url(url)}.html"
        try:
            html = fetch(url, cache_file, stats, session)
        except FetchError as exc:
            print(f"SKIP {url}: {exc.reason}")
            continue

        try:
            record = parse_book_detail(html, url, source_page)
        except ValueError as exc:
            print(f"PARSE FAILED {url}: {exc}")
            stats.failed_pages += 1
            stats.errors.append({"url": url, "status": None, "reason": str(exc)})
            continue

        raw_records.append(record)

    print(f"detail_pages={len(raw_records)}")
    if raw_records:
        print("Sample raw record:")
        print(json.dumps(raw_records[0], indent=2, ensure_ascii=False))

    return raw_records


def normalize_and_validate(raw_records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Stage 4: clean, validate, and de-dupe by canonical product_url."""
    valid: dict[str, dict] = {}  # keyed by product_url -> keeps it de-duped
    errors: list[dict] = []

    for raw in raw_records:
        try:
            price_gbp = price_to_float(raw["price_text"])
            record = BookRecord(**{**raw, "price_gbp": price_gbp})
        except (ValidationError, ValueError, KeyError) as exc:
            errors.append({"product_url": raw.get("product_url"), "reason": str(exc)})
            continue

        # model_dump(mode="json") turns HttpUrl back into a plain string
        valid[str(record.product_url)] = record.model_dump(mode="json")

    return list(valid.values()), errors


def main() -> None:
    parser = argparse.ArgumentParser(description="The polite scraper")
    parser.add_argument(
        "--inject-fake-url",
        action="store_true",
        help="Add one made-up book URL on purpose, to prove Stage 5 survives it.",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Delete the local cache first and re-fetch everything.",
    )
    args = parser.parse_args()

    if args.no_cache and CACHE_DIR.exists():
        shutil.rmtree(CACHE_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    start_time = datetime.now(timezone.utc)
    started_at = time.monotonic()
    stats = FetchStats()
    session = requests.Session()

    book_urls = discover_catalogue(session, stats)

    if args.inject_fake_url:
        fake_url = urljoin(
            START_URL, "catalogue/this-book-does-not-exist_99999/index.html"
        )
        book_urls.append(fake_url)
        print(f"INJECTED FAKE URL: {fake_url}")

    raw_records = collect_raw_records(book_urls, session, stats)
    valid_records, validation_errors = normalize_and_validate(raw_records)

    BOOKS_JSON_PATH.write_text(
        json.dumps(valid_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    ERRORS_JSON_PATH.write_text(
        json.dumps(stats.errors + validation_errors, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    duration_seconds = round(time.monotonic() - started_at, 2)
    run_report = {
        "start_time": start_time.isoformat(),
        "duration_seconds": duration_seconds,
        "pages_fetched": stats.pages_fetched,
        "cache_hits": stats.cache_hits,
        "valid_records": len(valid_records),
        "invalid_records": len(validation_errors),
        "failed_pages": stats.failed_pages,
    }
    RUN_REPORT_PATH.write_text(
        json.dumps(run_report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(json.dumps(run_report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
