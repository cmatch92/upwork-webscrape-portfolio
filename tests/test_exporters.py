"""Network-free tests for CSV, JSON, and optional Sheets delivery."""

import csv
import json
from decimal import Decimal
from pathlib import Path

import pytest

from scraper_demo.exporters import CSV_COLUMNS, write_csv, write_json
from scraper_demo.google_sheets import export_to_google_sheets
from scraper_demo.models import Product
import scraper_demo.google_sheets as google_sheets_module


def sample_product() -> Product:
    return Product(
        title="Sample Book",
        price_gbp=Decimal("12.34"),
        availability="In stock (10 available)",
        rating=4,
        product_url="https://books.toscrape.com/catalogue/sample_1/index.html",
        source_page_url="https://books.toscrape.com/catalogue/page-1.html",
    )


def test_csv_and_json_export_round_trip(tmp_path: Path) -> None:
    product = sample_product()
    csv_path = write_csv([product], tmp_path / "nested" / "books.csv")
    json_path = write_json([product], tmp_path / "nested" / "books.json")

    with csv_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))
    json_rows = json.loads(json_path.read_text(encoding="utf-8"))

    assert rows[0]["title"] == "Sample Book"
    assert rows[0]["price_gbp"] == "12.34"
    assert list(rows[0]) == CSV_COLUMNS
    assert json_rows[0]["rating"] == 4
    assert json_rows[0]["product_url"] == product.product_url


def test_sheets_export_creates_new_worksheet_and_writes_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    credentials = tmp_path / "service-account-demo.json"
    credentials.write_text("test-only placeholder", encoding="utf-8")
    worksheet = FakeWorksheet()
    spreadsheet = FakeSpreadsheet(worksheet)
    monkeypatch.setattr(
        google_sheets_module.gspread,
        "service_account",
        lambda filename: FakeClient(spreadsheet),
    )

    title = export_to_google_sheets(
        [sample_product()],
        "demo-spreadsheet-id",
        credentials,
    )

    assert title.startswith("demo_")
    assert spreadsheet.added_title == title
    assert worksheet.range_name == "A1"
    assert worksheet.values[0] == CSV_COLUMNS
    assert worksheet.values[1][0] == "Sample Book"
    assert worksheet.values[1][1] == "12.34"


class FakeWorksheet:
    def __init__(self) -> None:
        self.title = ""
        self.range_name: str | None = None
        self.values: list[list[str]] = []

    def update(self, values: list[list[str]], range_name: str) -> None:
        self.values = values
        self.range_name = range_name


class FakeSpreadsheet:
    def __init__(self, worksheet: FakeWorksheet) -> None:
        self.worksheet = worksheet
        self.added_title: str | None = None

    def add_worksheet(self, title: str, rows: int, cols: int) -> FakeWorksheet:
        self.added_title = title
        self.worksheet.title = title
        return self.worksheet


class FakeClient:
    def __init__(self, spreadsheet: FakeSpreadsheet) -> None:
        self.spreadsheet = spreadsheet

    def open_by_key(self, spreadsheet_id: str) -> FakeSpreadsheet:
        assert spreadsheet_id == "demo-spreadsheet-id"
        return self.spreadsheet
