"""Stage 3: read one book's detail page into a raw record.

Only ever store what was really on the page. A missing description
becomes None (null in JSON) — we never invent text.
"""

from datetime import datetime, timezone

from bs4 import BeautifulSoup


def parse_book_detail(html: str, product_url: str, source_page: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    # Aim at the product area, not the whole document — this keeps the
    # selectors safe even if the page grows a second price somewhere.
    main = soup.select_one("div.product_main")
    if main is None:
        raise ValueError(f"Could not find the product area on {product_url}")

    title_tag = main.select_one("h1")
    title = title_tag.get_text(strip=True) if title_tag else ""

    price_tag = main.select_one("p.price_color")
    price_text = price_tag.get_text(strip=True) if price_tag else ""

    availability_tag = main.select_one("p.availability")
    availability_text = (
        availability_tag.get_text(strip=True) if availability_tag else ""
    )

    rating_tag = main.select_one("p.star-rating")
    rating_text = None
    if rating_tag is not None:
        classes = rating_tag.get("class", [])
        rating_text = next((c for c in classes if c != "star-rating"), None)

    description = None
    description_heading = soup.select_one("#product_description")
    if description_heading is not None:
        description_p = description_heading.find_next_sibling("p")
        if description_p is not None:
            description = description_p.get_text(strip=True)

    return {
        "title": title,
        "product_url": product_url,
        "price_text": price_text,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": source_page,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
