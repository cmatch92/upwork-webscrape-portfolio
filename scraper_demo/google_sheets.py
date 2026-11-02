"""Optional Google Sheets exporter that never overwrites an existing tab."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

import gspread

from scraper_demo.exporters import CSV_COLUMNS
from scraper_demo.models import Product


def export_to_google_sheets(
    products: Sequence[Product],
    spreadsheet_id: str,
    credentials_path: Path,
) -> str:
    """Create a timestamped worksheet and write a header plus product rows."""
    if not spreadsheet_id.strip():
        raise ValueError("A Google Sheets spreadsheet ID is required")
    if not credentials_path.is_file():
        raise FileNotFoundError(
            f"Google service-account credentials were not found: {credentials_path}"
        )

    client = gspread.service_account(filename=str(credentials_path))
    spreadsheet = client.open_by_key(spreadsheet_id)
    worksheet_title = datetime.now(timezone.utc).strftime("demo_%Y%m%d_%H%M%S_%f")
    # A fresh tab makes the opt-in export reversible and avoids clearing client data.
    worksheet = spreadsheet.add_worksheet(
        title=worksheet_title,
        rows=max(len(products) + 1, 2),
        cols=len(CSV_COLUMNS),
    )
    values = [CSV_COLUMNS]
    values.extend(
        [product.model_dump(mode="json")[column] for column in CSV_COLUMNS]
        for product in products
    )
    worksheet.update(values=values, range_name="A1")
    return worksheet.title
