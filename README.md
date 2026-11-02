# Sample Outcome: 40 Sandbox Records from 2 Paginated Pages

> Independent public-sandbox demo; not client work.

## The Problem

Collect consistent product data across catalog pages, tolerate temporary failures, and deliver structured files.

## The Solution

The typed Python CLI targets only Books to Scrape. Pydantic validates records; bounded pagination, polite delays, transient-error retries with exponential backoff, and logs support reliable runs. It exports CSV/JSON; optional Google Sheets creates a new worksheet. Tests use local mocks.

## The Result

**Sample data, verified demo (2026-11-02):** 40 records from 2 pages; CSV and JSON generated. A five-row excerpt is available in [`sample_output/books_sample.csv`](sample_output/books_sample.csv). **Sample test result:** 7 local tests passed. Any spreadsheet export must be identified as a sandbox demo. These are not client outcomes or guarantees.

## Pagination and Request Safety

The scraper follows the sandbox's `next` link and stops at the configured page limit (2 by default; maximum 50), when no next link exists, or if a pagination loop is detected. It waits at least one second between page requests and uses request timeouts plus up to three attempts for connection/time-out errors, HTTP 429, and server errors, with exponential backoff. Requests are restricted to HTTPS on `books.toscrape.com`; redirects are not followed.

These are polite reliability measures, not anti-bot circumvention. The project does not use stealth, proxy rotation, CAPTCHA solving, or login/access-control bypasses. Use only a permitted sandbox or an authorized source, check its current guidance, and stop if asked.

## Skills Demonstrated

- Typed Python, modular design, Pydantic, HTML parsing, and hostname validation
- HTTP timeouts, pagination, polite pacing, retry/backoff, structured logs
- CSV/JSON export, optional Sheets, mocked pytest, and credential hygiene

## How to Run

Python 3.10+; internet is required for the live demo, not tests.

```powershell
cd "C:\Users\Drip\Desktop\upwork webscrape portfolio"; py -m venv .venv
.\.venv\Scripts\Activate.ps1; python -m pip install -r requirements.txt
python run_scraper.py; pytest
```

Default: 2 pages, 1-second minimum delay, files in `output\`. Run `python run_scraper.py --help` for options.

Optional Sheets: set `GOOGLE_APPLICATION_CREDENTIALS` (private service-account JSON) and `GOOGLE_SHEETS_SPREADSHEET_ID`, then run `python run_scraper.py --google-sheets`. Never commit credentials.

The requested Google spreadsheet returned HTTP 403 to the configured service account, so no cloud write or cloud screenshot is claimed. A formatted local import-ready workbook is included as `sample_output/books_sample_import_ready.xlsx`; share the destination sheet with the service-account email as Editor and retry.

## Ethical/Legal Notes

Use only authorized targets; check terms, robots guidance, privacy rules, and applicable law. Keep rates low, minimize collection, and stop if asked or the service signals distress. No CAPTCHA, login, access-control, paywall, or rate-limit bypass is included. The allowlist is not authorization.

## Upwork Screenshots to Capture

1. [`screenshots/01_scraper_log.png`](screenshots/01_scraper_log.png) — demo log showing pagination and a clearly labeled locally simulated retry.
2. [`screenshots/02_csv_json_preview.png`](screenshots/02_csv_json_preview.png) — sample data shown as clean CSV/JSON columns.
3. [`screenshots/03_spreadsheet_import_preview.png`](screenshots/03_spreadsheet_import_preview.png) — local Excel preview for Google Sheets import; not a Google Cloud screenshot.

Rendered evidence panels are based on the demo output; the retry event is locally simulated, not a reported site failure. Replace or supplement these with your own direct terminal, file-viewer, and Google Sheets captures as needed. Do not present sample metrics as client results. Keep credentials and unrelated personal information out of screenshots.

## Repository

Private GitHub repository: [cmatch92/upwork-webscrape-portfolio](https://github.com/cmatch92/upwork-webscrape-portfolio). Grant access to reviewers before sharing this link.
