"""Validated record schema for the Books to Scrape demo."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class Product(BaseModel):
    """One product extracted from a public sandbox catalog page."""

    model_config = ConfigDict(frozen=True)

    title: str = Field(min_length=1)
    price_gbp: Decimal = Field(ge=0)
    availability: str = Field(min_length=1)
    rating: int | None = Field(default=None, ge=1, le=5)
    product_url: str = Field(min_length=1)
    source_page_url: str = Field(min_length=1)
