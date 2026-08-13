"""
Stage 1 & Stage 5: a polite, cached HTTP fetcher.

Rules encoded here:
- always send an identifying User-Agent
- always set a timeout
- always check the status code before trusting the response
- cache every successful fetch to disk; re-reads never touch the network
- retry timeouts and 5xx once; NEVER retry 404 or 403
- sleep a little between real (non-cached) requests
"""

import time
from dataclasses import dataclass, field
from pathlib import Path

import requests

from config import (
    DELAY_BETWEEN_REQUESTS_SECONDS,
    MAX_RETRIES,
    REQUEST_TIMEOUT_SECONDS,
    USER_AGENT,
)


class FetchError(Exception):
    """Raised when a page could not be retrieved successfully."""

    def __init__(self, url: str, status_code: int | None, reason: str = ""):
        self.url = url
        self.status_code = status_code
        self.reason = reason or f"status={status_code}"
        super().__init__(f"Fetch failed for {url}: {self.reason}")


@dataclass
class FetchStats:
    """Tracks honest numbers for the final run report."""

    pages_fetched: int = 0     # real network requests that returned 200
    cache_hits: int = 0        # served from local cache
    failed_pages: int = 0      # pages that ultimately failed
    retried: int = 0
    errors: list = field(default_factory=list)  # [{url, status, reason}]


def _cache_path_for(url: str, cache_dir: Path, name_hint: str) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir / f"{name_hint}.html"


def fetch(
    url: str,
    cache_file: Path,
    stats: FetchStats,
    session: requests.Session | None = None,
) -> str:
    """
    Fetch `url`, using `cache_file` as a persistent cache.

    Returns the page HTML as text. Raises FetchError if the page could
    not be retrieved (after retries where appropriate).
    """
    if cache_file.exists():
        stats.cache_hits += 1
        html = cache_file.read_text(encoding="utf-8")
        print(f"CACHE HIT {url} size={len(html)}")
        return html

    sess = session or requests
    attempt = 0

    while True:
        try:
            response = sess.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            if attempt < MAX_RETRIES:
                attempt += 1
                stats.retried += 1
                time.sleep(1 + attempt)
                continue
            stats.failed_pages += 1
            stats.errors.append({"url": url, "status": None, "reason": str(exc)})
            raise FetchError(url, None, str(exc)) from exc

        status = response.status_code

        if status == 200:
            # requests sometimes guesses the wrong encoding from the
            # response headers (we saw "Â£" instead of "£" for this
            # site) — force UTF-8, which is what the site actually sends.
            response.encoding = "utf-8"
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(response.text, encoding="utf-8")
            stats.pages_fetched += 1
            print(f"FETCH {url} status=200 size={len(response.text)}")
            time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)
            return response.text

        if status in (404, 403):
            # Never retry: the page doesn't exist, or we were told no.
            stats.failed_pages += 1
            stats.errors.append({"url": url, "status": status, "reason": "not retried"})
            raise FetchError(url, status)

        if 500 <= status < 600 and attempt < MAX_RETRIES:
            attempt += 1
            stats.retried += 1
            time.sleep(1 + attempt)
            continue

        stats.failed_pages += 1
        stats.errors.append({"url": url, "status": status, "reason": "unexpected status"})
        raise FetchError(url, status)
