"""Local file exporters for the validated demo records."""

import csv
import json
from pathlib import Path
from typing import Sequence

from scraper_demo.models import Product

CSV_COLUMNS = list(Product.model_fields)


def write_csv(products: Sequence[Product], output_path: Path) -> Path:
    """Write records as a spreadsheet-friendly UTF-8 CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        # Both formats derive from the same validated schema to keep deliveries consistent.
        writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(product.model_dump(mode="json") for product in products)
    return output_path


def write_json(products: Sequence[Product], output_path: Path) -> Path:
    """Write records as an indented UTF-8 JSON array."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = [product.model_dump(mode="json") for product in products]
    with output_path.open("w", encoding="utf-8") as json_file:
        json.dump(data, json_file, indent=2, ensure_ascii=False)
        json_file.write("\n")
    return output_path
