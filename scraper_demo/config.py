"""Validated settings and safety boundaries for the demo scraper."""

from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

ALLOWED_HOST = "books.toscrape.com"
DEFAULT_START_URL = "https://books.toscrape.com/catalogue/page-1.html"


class ScraperConfig(BaseModel):
    """Settings for a bounded, politely paced Books to Scrape run."""

    model_config = ConfigDict(frozen=True)

    start_url: str = DEFAULT_START_URL
    max_pages: int = Field(default=2, ge=1, le=50)
    request_delay_seconds: float = Field(default=1.0, ge=0.5)
    request_timeout_seconds: float = Field(default=15.0, gt=0)
    output_dir: Path = Path("output")
    google_sheets_spreadsheet_id: str | None = None
    google_credentials_path: Path | None = None

    @field_validator("start_url")
    @classmethod
    def restrict_start_url_to_sandbox(cls, value: str) -> str:
        """Prevent the demo from being repurposed for arbitrary hosts."""
        parts = urlsplit(value)
        if (
            parts.scheme != "https"
            or parts.hostname != ALLOWED_HOST
            or parts.username is not None
            or parts.password is not None
        ):
            raise ValueError(f"start_url must use HTTPS on {ALLOWED_HOST}")
        return value
