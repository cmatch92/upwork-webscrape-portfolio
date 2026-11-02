"""Run the bounded Books to Scrape demo and export CSV/JSON results."""

import argparse
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import gspread
import requests
from google.auth.exceptions import GoogleAuthError

from scraper_demo.config import DEFAULT_START_URL, ScraperConfig
from scraper_demo.exporters import write_csv, write_json
from scraper_demo.google_sheets import export_to_google_sheets
from scraper_demo.scraper import BooksToScrapeScraper

LOGGER = logging.getLogger("scraper_demo")


def build_parser() -> argparse.ArgumentParser:
    """Define explicit, bounded options for a reproducible demo run."""
    parser = argparse.ArgumentParser(
        description="Scrape the Books to Scrape public practice sandbox."
    )
    parser.add_argument("--start-url", default=DEFAULT_START_URL)
    parser.add_argument("--max-pages", type=int, default=2, help="Page limit (1-50)")
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Seconds between page requests (minimum 0.5)",
    )
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    parser.add_argument(
        "--google-sheets",
        action="store_true",
        help="Also write to a new worksheet using the configured service account",
    )
    return parser


def _google_sheets_config(config: ScraperConfig) -> tuple[str, Path]:
    """Validate opt-in Sheets settings before making any network requests."""
    spreadsheet_id = config.google_sheets_spreadsheet_id
    credentials_path = config.google_credentials_path
    if not spreadsheet_id:
        raise ValueError(
            "Set GOOGLE_SHEETS_SPREADSHEET_ID before using --google-sheets"
        )
    if credentials_path is None:
        raise ValueError(
            "Set GOOGLE_APPLICATION_CREDENTIALS before using --google-sheets"
        )
    if not credentials_path.is_file():
        raise FileNotFoundError(
            f"Google service-account credentials were not found: {credentials_path}"
        )
    return spreadsheet_id, credentials_path


def main(argv: list[str] | None = None) -> int:
    """Run scraping and exporters; return a process-friendly exit status."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    args = build_parser().parse_args(argv)
    try:
        config = ScraperConfig(
            start_url=args.start_url,
            max_pages=args.max_pages,
            request_delay_seconds=args.delay,
            request_timeout_seconds=args.timeout,
            output_dir=args.output_dir,
            google_sheets_spreadsheet_id=os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID"),
            google_credentials_path=(
                Path(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
                if os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
                else None
            ),
        )
        sheets_config = _google_sheets_config(config) if args.google_sheets else None

        products, pages_visited = BooksToScrapeScraper(config).scrape()

        config.output_dir.mkdir(parents=True, exist_ok=True)
        run_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        csv_path = write_csv(products, config.output_dir / f"books_{run_stamp}.csv")
        json_path = write_json(products, config.output_dir / f"books_{run_stamp}.json")
        LOGGER.info("CSV saved to %s", csv_path.resolve())
        LOGGER.info("JSON saved to %s", json_path.resolve())
        LOGGER.info(
            "Demo summary: %d records from %d pages",
            len(products),
            pages_visited,
        )

        if sheets_config is not None:
            worksheet_title = export_to_google_sheets(
                products,
                *sheets_config,
            )
            LOGGER.info("Google Sheets export created worksheet %s", worksheet_title)
    except (
        GoogleAuthError,
        OSError,
        requests.RequestException,
        ValueError,
        gspread.exceptions.GSpreadException,
    ) as error:
        LOGGER.error("Scraper run failed: %s", error)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
