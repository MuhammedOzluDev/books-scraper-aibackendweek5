"""Stage 2: read a catalogue page — which books, and what's next."""

from urllib.parse import urljoin

from bs4 import BeautifulSoup


def extract_book_links(html: str, page_url: str) -> list[str]:
    """Absolute URLs of every book listed on this catalogue page."""
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for article in soup.select("article.product_pod"):
        anchor = article.select_one("h3 a")
        if anchor and anchor.get("href"):
            links.append(urljoin(page_url, anchor["href"]))
    return links


def extract_next_page_url(html: str, page_url: str) -> str | None:
    """The catalogue's own 'next' link, resolved to an absolute URL, or None."""
    soup = BeautifulSoup(html, "html.parser")
    next_anchor = soup.select_one("li.next a")
    if next_anchor and next_anchor.get("href"):
        return urljoin(page_url, next_anchor["href"])
    return None
