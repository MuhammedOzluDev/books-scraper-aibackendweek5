"""
Parser tests (stretch goal): five small, network-free checks.

Run with:
    python -m pytest tests/ -v
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest  # noqa: E402

from book_parser import parse_book_detail  # noqa: E402
from catalogue import extract_book_links, extract_next_page_url  # noqa: E402
from normalize import price_to_float  # noqa: E402

CATALOGUE_HTML = """
<html><body>
<ol class="row">
  <li><article class="product_pod">
    <h3><a href="catalogue/book-one_1/index.html" title="Book One">Book One</a></h3>
  </article></li>
  <li><article class="product_pod">
    <h3><a href="catalogue/book-two_2/index.html" title="Book Two">Book Two</a></h3>
  </article></li>
  <li><article class="product_pod">
    <h3><a href="catalogue/book-one_1/index.html" title="Book One">Book One (dup link)</a></h3>
  </article></li>
</ol>
<ul class="pager">
  <li class="next"><a href="catalogue/page-2.html">next</a></li>
</ul>
</body></html>
"""

BOOK_HTML_FULL = """
<html><body>
<div class="col-sm-6 product_main">
  <h1>A Light in the Attic</h1>
  <p class="price_color">£51.77</p>
  <p class="instock availability">
    <i class="icon-ok"></i> In stock (22 available)
  </p>
  <p class="star-rating Three"><i class="icon-star"></i></p>
</div>
<div id="product_description" class="sub-header">
  <h2>Product Description</h2>
</div>
<p>It's hard to imagine a world without A Light in the Attic.</p>
</body></html>
"""

BOOK_HTML_NO_DESCRIPTION = """
<html><body>
<div class="col-sm-6 product_main">
  <h1>Sharp Objects</h1>
  <p class="price_color">£47.82</p>
  <p class="instock availability">
    <i class="icon-ok"></i> In stock (20 available)
  </p>
  <p class="star-rating Four"><i class="icon-star"></i></p>
</div>
</body></html>
"""


def test_price_to_float_handles_currency_symbol():
    assert price_to_float("£51.77") == 51.77


def test_price_to_float_rejects_unparseable_text():
    with pytest.raises(ValueError):
        price_to_float("free!")


def test_extract_book_links_deduplicates_and_makes_absolute_urls():
    page_url = "https://books.toscrape.com/index.html"
    links = extract_book_links(CATALOGUE_HTML, page_url)
    unique = list(dict.fromkeys(links))

    assert len(links) == 3          # 3 anchors on the page
    assert len(unique) == 2         # but only 2 distinct books
    assert all(link.startswith("https://books.toscrape.com/") for link in links)


def test_extract_next_page_url_resolves_relative_link():
    page_url = "https://books.toscrape.com/index.html"
    next_url = extract_next_page_url(CATALOGUE_HTML, page_url)
    assert next_url == "https://books.toscrape.com/catalogue/page-2.html"


def test_parse_book_detail_handles_missing_description_as_none():
    record = parse_book_detail(
        BOOK_HTML_NO_DESCRIPTION,
        product_url="https://books.toscrape.com/catalogue/sharp-objects_2/index.html",
        source_page="https://books.toscrape.com/catalogue/page-1.html",
    )
    assert record["description"] is None
    assert record["title"] == "Sharp Objects"
    assert record["rating_text"] == "Four"


def test_parse_book_detail_extracts_all_eight_fields_when_present():
    record = parse_book_detail(
        BOOK_HTML_FULL,
        product_url="https://books.toscrape.com/catalogue/a-light-in-the-attic_1/index.html",
        source_page="https://books.toscrape.com/catalogue/page-1.html",
    )
    expected_keys = {
        "title",
        "product_url",
        "price_text",
        "availability_text",
        "rating_text",
        "description",
        "source_page",
        "fetched_at",
    }
    assert set(record.keys()) == expected_keys
    assert record["price_text"] == "£51.77"
    assert "hard to imagine" in record["description"]
