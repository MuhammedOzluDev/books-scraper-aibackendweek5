"""Stage 4: turn raw scraped text into clean, typed values."""

import re


def price_to_float(price_text: str) -> float:
    """
    "£51.77" -> 51.77

    Keeps only digits and the decimal point, so it also copes with
    other currency symbols or stray whitespace without extra config.
    """
    cleaned = re.sub(r"[^\d.]", "", price_text or "")
    if not cleaned:
        raise ValueError(f"Could not parse a price out of {price_text!r}")
    return float(cleaned)
