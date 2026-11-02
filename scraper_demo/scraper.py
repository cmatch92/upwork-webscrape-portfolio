"""HTTP scraper for the Books to Scrape public practice sandbox."""

import logging
import time
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup, Tag
from pydantic import ValidationError
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from scraper_demo.config import ALLOWED_HOST, ScraperConfig
from scraper_demo.models import Product

LOGGER = logging.getLogger(__name__)
RATING_BY_CLASS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def _is_transient_error(error: BaseException) -> bool:
    """Retry network failures, HTTP 429, and server-side HTTP errors only."""
    if isinstance(error, (requests.ConnectionError, requests.Timeout)):
        return True
    if isinstance(error, requests.HTTPError) and error.response is not None:
        return error.response.status_code == 429 or error.response.status_code >= 500
    return False


class BooksToScrapeScraper:
    """Fetch and validate product cards from the allowlisted sandbox."""

    def __init__(
        self,
        config: ScraperConfig,
        session: requests.Session | None = None,
    ) -> None:
        self.config = config
        self.session = session or requests.Session()
        self.session.headers.update(
            {"User-Agent": "PortfolioScraperDemo/1.0 (educational sample)"}
        )

    @retry(
        retry=retry_if_exception(_is_transient_error),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        stop=stop_after_attempt(3),
        before_sleep=before_sleep_log(LOGGER, logging.WARNING),
        reraise=True,
    )
    def _get_page(self, url: str) -> requests.Response:
        """Request one allowlisted page with timeout and transient-error retries."""
        self._assert_allowed_url(url)
        # A redirect could cross the host allowlist, so each request is checked directly.
        response = self.session.get(
            url,
            timeout=self.config.request_timeout_seconds,
            allow_redirects=False,
        )
        if response.is_redirect:
            raise requests.HTTPError(
                f"Redirects are disabled for the sandbox request: {url}",
                response=response,
            )
        response.raise_for_status()
        # Requests defaults some HTML responses to Latin-1; detect the actual page encoding.
        response.encoding = response.apparent_encoding or response.encoding
        return response

    def scrape(self) -> tuple[list[Product], int]:
        """Scrape up to the configured page limit and return records and page count."""
        products: list[Product] = []
        visited_urls: set[str] = set()
        page_url = self.config.start_url

        while len(visited_urls) < self.config.max_pages:
            if page_url in visited_urls:
                LOGGER.warning("Pagination loop detected at %s; stopping safely", page_url)
                break
            if visited_urls:
                # The delay demonstrates pacing between page requests, not just retries.
                time.sleep(self.config.request_delay_seconds)

            response = self._get_page(page_url)
            visited_urls.add(page_url)
            page_products, next_url = self._parse_page(response.text, page_url)
            products.extend(page_products)
            LOGGER.info(
                "Parsed page %d with %d products: %s",
                len(visited_urls),
                len(page_products),
                page_url,
            )

            if next_url is None:
                break
            if len(visited_urls) >= self.config.max_pages:
                LOGGER.info("Reached configured page limit (%d)", self.config.max_pages)
                break
            page_url = next_url

        LOGGER.info(
            "Scrape complete: %d pages visited, %d products parsed",
            len(visited_urls),
            len(products),
        )
        return products, len(visited_urls)

    def _parse_page(
        self, html: str, page_url: str
    ) -> tuple[list[Product], str | None]:
        """Parse product cards and a same-host pagination link."""
        soup = BeautifulSoup(html, "html.parser")
        products: list[Product] = []
        for card in soup.select("article.product_pod"):
            try:
                products.append(self._parse_product(card, page_url))
            except (InvalidOperation, ValidationError, ValueError) as error:
                LOGGER.warning("Skipping malformed product card on %s: %s", page_url, error)

        next_anchor = soup.select_one("li.next a")
        if next_anchor is None:
            return products, None
        next_href = next_anchor.get("href")
        if not isinstance(next_href, str) or not next_href.strip():
            LOGGER.warning("Ignoring pagination link without an href on %s", page_url)
            return products, None

        next_url = urljoin(page_url, next_href)
        self._assert_allowed_url(next_url)
        return products, next_url

    def _parse_product(self, card: Tag, page_url: str) -> Product:
        """Convert one product card into a validated portfolio record."""
        title_link = card.select_one("h3 a")
        price_element = card.select_one(".price_color")
        availability_element = card.select_one(".availability")
        if title_link is None or price_element is None or availability_element is None:
            raise ValueError("required title, price, or availability element is missing")

        title = title_link.get("title")
        href = title_link.get("href")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("product title is empty")
        if not isinstance(href, str) or not href.strip():
            raise ValueError("product link is missing")

        price_text = price_element.get_text(strip=True).replace("£", "").replace(",", "")
        try:
            price = Decimal(price_text)
        except InvalidOperation as error:
            raise ValueError(f"invalid GBP price: {price_text!r}") from error

        rating_element = card.select_one("p.star-rating")
        rating_classes = rating_element.get("class", []) if rating_element else []
        rating_class = next(
            (name for name in rating_classes if name in RATING_BY_CLASS),
            None,
        )
        product_url = urljoin(page_url, href)
        self._assert_allowed_url(product_url)

        return Product(
            title=title.strip(),
            price_gbp=price,
            availability=availability_element.get_text(" ", strip=True),
            rating=RATING_BY_CLASS.get(rating_class) if rating_class else None,
            product_url=product_url,
            source_page_url=page_url,
        )

    @staticmethod
    def _assert_allowed_url(url: str) -> None:
        """Enforce HTTPS and the practice site's exact hostname on every request."""
        parts = urlsplit(url)
        if (
            parts.scheme != "https"
            or parts.hostname != ALLOWED_HOST
            or parts.username is not None
            or parts.password is not None
        ):
            raise ValueError(f"Refusing URL outside the HTTPS {ALLOWED_HOST} sandbox: {url}")
