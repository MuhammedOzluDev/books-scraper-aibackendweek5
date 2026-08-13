"""Stage 4: the shape of a record we trust enough to store."""

from typing import Optional

from pydantic import BaseModel, HttpUrl, field_validator


class BookRecord(BaseModel):
    title: str
    product_url: HttpUrl          # canonical identity of the record
    price_text: str               # original text, kept for provenance
    price_gbp: float              # normalized, comparable number
    availability_text: str
    rating_text: Optional[str] = None
    description: Optional[str] = None
    source_page: HttpUrl
    fetched_at: str

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("title must not be blank")
        return v

    @field_validator("price_gbp")
    @classmethod
    def price_not_negative(cls, v: float) -> float:
        if v < 0:
            raise ValueError("price_gbp must not be negative")
        return v
