# The Polite Scraper

A small, polite scraping pipeline for [Books to Scrape](https://books.toscrape.com/) —
a public sandbox site built specifically for practising web scraping.

It downloads the first 3 catalogue pages, visits all 60 book pages, turns
messy HTML into clean, schema-checked JSON, survives a broken page without
crashing, and ends every run with an honest report.

## Target classification (Stage 0)

- **Site:** `https://books.toscrape.com/`
- **Why this site:** its own homepage states it is a sandbox built
  specifically for people to practise web scraping on — it is not a real
  bookstore.
- **Scope:** only the first 3 catalogue pages (`index.html`, `page-2.html`,
  `page-3.html`), and the ~60 individual book pages linked from them.
  Nothing else on the site is touched.
- **Data collected:** title, price, stock text, star rating, description,
  and the URL/timestamp each fact came from — all public, non-personal
  product listing data.
- **`robots.txt` check:** Requested `https://books.toscrape.com/robots.txt`
  — received `404 Not Found`. No robots file found. A missing file is not
  permission, just an absence of a rule; I limited my scraping to the
  first 3 catalogue pages as documented above regardless.
- I will not reuse this code on another site without checking its rules
  and terms first.

## Lane & tools

- Python 3.10+
- `requests` — HTTP
- `BeautifulSoup` (`beautifulsoup4`) — HTML parsing
- `pydantic` — schema validation
- `pytest` — parser unit tests (network-free, using saved fixtures)

## How to run it

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the full pipeline
python src/main.py
```

This prints progress for each stage and writes three files to `output/`:

- `output/books.json` — 60 validated, unique records
- `output/errors.json` — any records/pages that failed, with a reason
- `output/run-report.json` — counts and timing for the run

**Prove Stage 5 (failure survival):** re-run with one made-up URL added on
purpose:

```bash
python src/main.py --inject-fake-url
```

`run-report.json` should show `"failed_pages": 1` while `books.json` still
holds the 60 good records.

**Force a clean re-fetch** (ignore the cache — use sparingly, be polite):

```bash
python src/main.py --no-cache
```

**Run the parser unit tests** (no network needed — they use saved HTML
fixtures):

```bash
python -m pytest tests/ -v
```

## Politeness rules this scraper follows

- Every real request sends an identifying `User-Agent`
  (see `src/config.py`).
- Every request has a timeout (`REQUEST_TIMEOUT_SECONDS` in `config.py`).
- The scraper waits at least 500ms between real (non-cached) requests.
- Every response's status code is checked before anything is trusted.
- Every successful fetch is cached to `cache/` — re-runs during
  development never hit the site again.
- Timeouts and `5xx` errors are retried once; `404` and `403` are **never**
  retried.

## Record schema

Raw record (Stage 3) — always these 8 keys, `description` may be `null`:

```json
{
  "title": "A Light in the Attic",
  "product_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
  "price_text": "£51.77",
  "availability_text": "In stock (22 available)",
  "rating_text": "Three",
  "description": "...",
  "source_page": "https://books.toscrape.com/index.html",
  "fetched_at": "2026-08-13T21:35:10.987646+00:00"
}
```

Validated record (Stage 4, `output/books.json`) — the raw record plus a
normalized numeric price, validated against a Pydantic schema
(`src/schema.py`):

```json
{
  "title": "A Light in the Attic",
  "product_url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
  "price_text": "£51.77",
  "price_gbp": 51.77,
  "availability_text": "In stock (22 available)",
  "rating_text": "Three",
  "description": "...",
  "source_page": "https://books.toscrape.com/index.html",
  "fetched_at": "2026-08-13T21:35:10.987646+00:00"
}
```

`product_url` is each record's canonical identity — records are de-duped
by this field, so re-running the scraper produces the same 60 records, not
120.

## Sample run report

Real output from `python src/main.py`:

```json
{
  "start_time": "2026-08-13T21:35:10.824539+00:00",
  "duration_seconds": 0.75,
  "pages_fetched": 0,
  "cache_hits": 63,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0
}
```

(`pages_fetched: 0` and `cache_hits: 63` here because this particular run
read entirely from the local cache built by an earlier run — proof the
caching and idempotency requirements work.)

## One honest limitation

`source_page` on every record is currently set to the catalogue's start
URL rather than the exact catalogue page each specific book was
discovered on. It's still a valid page on the site, but not the most
precise possible provenance — a small improvement would be to thread the
originating catalogue page through to each book record.

## Ethics note

- Use an official API instead of scraping whenever one exists.
- Never bypass logins, paywalls, CAPTCHAs, or explicit blocks.
- Only collect the data actually needed for the task at hand.
- Identify yourself honestly (User-Agent) and go slowly — a scraper should
  be a polite guest, not a burden on someone else's server.

## Project structure

```
scraper/
├── src/
│   ├── main.py          # orchestrates all stages
│   ├── config.py         # constants (user-agent, timeouts, paths)
│   ├── fetcher.py        # polite, cached HTTP fetching
│   ├── catalogue.py      # catalogue page parsing (links + pagination)
│   ├── book_parser.py    # book detail page parsing
│   ├── normalize.py      # price text -> float
│   └── schema.py         # Pydantic record schema
├── tests/
│   └── test_parsing.py   # network-free parser unit tests
├── cache/                 # gitignored — saved HTML, rebuilt on demand
├── output/
│   ├── books.json
│   ├── errors.json
│   └── run-report.json
├── requirements.txt
└── .gitignore
```