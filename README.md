# Sample Outcome: 40 Sandbox Records from 2 Paginated Pages

> Independent public-sandbox demo; not client work.

## The Problem

Collect consistent product data across catalog pages, tolerate temporary failures, and deliver structured files.

## The Solution

The typed Python CLI targets only Books to Scrape. Pydantic validates records; bounded pagination, polite delays, transient-error retries with exponential backoff, and logs support reliable runs. It exports CSV/JSON; optional Google Sheets creates a new worksheet. Tests use local mocks.

## The Result

**Sample data, verified demo (2026-11-02):** 40 records from 2 pages; CSV and JSON generated. The same 40 sandbox records were written to a new Google Sheets worksheet and read back for verification: 6 columns, 40 data rows plus a header. [Open the sample worksheet](https://docs.google.com/spreadsheets/d/1dS6cU-9XPqrgLHxGFFdFnTu7DexXBYsA_SdhEJCM0rg/edit?gid=2096370909#gid=2096370909). A five-row CSV excerpt is available in [`sample_output/books_sample.csv`](sample_output/books_sample.csv). **Sample test result:** 7 local tests passed. These are not client outcomes or guarantees.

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

## Upwork Screenshots and Artifacts

1. [`screenshots/01_scraper_log.png`](screenshots/01_scraper_log.png) — run log with pagination; retry is clearly identified as locally simulated.
2. [`screenshots/02_csv_json_preview.png`](screenshots/02_csv_json_preview.png) — verified sample CSV/JSON fields.
3. [`screenshots/03_google_sheet.png`](screenshots/03_google_sheet.png) — rendered from values read back from the actual Google Sheets API. [`screenshots/03_google_sheet_browser_capture.png`](screenshots/03_google_sheet_browser_capture.png) is the direct browser UI capture.

Rendered previews are labeled; the retry event is locally simulated, not a reported site failure. The direct Sheets UI capture may show only part of the columns due to browser viewport limits; the linked worksheet and API-verified preview show the complete schema. Do not present sample metrics as client results. Keep credentials and unrelated personal information out of screenshots.

## Repository

Private GitHub repository: [cmatch92/upwork-webscrape-portfolio](https://github.com/cmatch92/upwork-webscrape-portfolio). Grant access to reviewers before sharing this link.
