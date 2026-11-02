"""Network-free tests for pagination, parsing, and host safety."""

from decimal import Decimal

import pytest
import requests

from scraper_demo.config import ScraperConfig
from scraper_demo.scraper import BooksToScrapeScraper
import scraper_demo.scraper as scraper_module


def product_card(title: str, href: str, price: str = "£51.77") -> str:
    return f"""
    <article class="product_pod">
      <p class="star-rating Three"></p>
      <h3><a href="{href}" title="{title}">{title}</a></h3>
      <p class="price_color">{price}</p>
      <p class="availability">In stock (10 available)</p>
    </article>
    """


def response_for(html: str, url: str) -> requests.Response:
    response = requests.Response()
    response.status_code = 200
    response.url = url
    response.encoding = "ISO-8859-1"
    response._content = html.encode("utf-8")
    return response


class FakeSession:
    def __init__(self, pages: dict[str, str]) -> None:
        self.headers: dict[str, str] = {}
        self.pages = pages
        self.requested_urls: list[str] = []

    def get(
        self,
        url: str,
        timeout: float,
        allow_redirects: bool = False,
    ) -> requests.Response:
        self.requested_urls.append(url)
        return response_for(self.pages[url], url)


def test_scrape_follows_next_page_and_waits_between_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first_url = "https://books.toscrape.com/catalogue/page-1.html"
    second_url = "https://books.toscrape.com/catalogue/page-2.html"
    pages = {
        first_url: (
            product_card("First Book", "first-book_1/index.html")
            + '<li class="next"><a href="page-2.html">next</a></li>'
        ),
        second_url: product_card("Second Book", "second-book_2/index.html"),
    }
    session = FakeSession(pages)
    waits: list[float] = []
    monkeypatch.setattr(scraper_module.time, "sleep", waits.append)
    config = ScraperConfig(max_pages=2, request_delay_seconds=0.5)

    products, pages_visited = BooksToScrapeScraper(config, session).scrape()

    assert pages_visited == 2
    assert [product.title for product in products] == ["First Book", "Second Book"]
    assert [product.rating for product in products] == [3, 3]
    assert [product.price_gbp for product in products] == [
        Decimal("51.77"),
        Decimal("51.77"),
    ]
    assert session.requested_urls == [first_url, second_url]
    assert session.headers["User-Agent"].startswith("PortfolioScraperDemo/")
    assert waits == [0.5]


def test_scraper_rejects_non_sandbox_start_url() -> None:
    with pytest.raises(ValueError, match="must use HTTPS"):
        ScraperConfig(start_url="https://example.com/catalogue/page-1.html")


def test_scraper_rejects_offsite_pagination_link() -> None:
    start_url = "https://books.toscrape.com/catalogue/page-1.html"
    page = (
        product_card("First Book", "first-book_1/index.html")
        + '<li class="next"><a href="https://example.com/next">next</a></li>'
    )
    scraper = BooksToScrapeScraper(
        ScraperConfig(max_pages=2),
        FakeSession({start_url: page}),
    )

    with pytest.raises(ValueError, match="Refusing URL outside"):
        scraper.scrape()


def test_scraper_does_not_follow_redirects_outside_the_sandbox() -> None:
    start_url = "https://books.toscrape.com/catalogue/page-1.html"

    class RedirectSession:
        def __init__(self) -> None:
            self.headers: dict[str, str] = {}
            self.requested_urls: list[str] = []

        def get(
            self,
            url: str,
            timeout: float,
            allow_redirects: bool = False,
        ) -> requests.Response:
            self.requested_urls.append(url)
            response = requests.Response()
            response.status_code = 302
            response.url = url
            response.headers["Location"] = "https://example.com/redirect"
            return response

    session = RedirectSession()
    scraper = BooksToScrapeScraper(ScraperConfig(max_pages=1), session)

    with pytest.raises(requests.HTTPError, match="Redirects are disabled"):
        scraper.scrape()

    assert session.requested_urls == [start_url]


def test_scraper_retries_server_errors_with_backoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start_url = "https://books.toscrape.com/catalogue/page-1.html"
    waits: list[float] = []
    monkeypatch.setattr(
        BooksToScrapeScraper._get_page.retry,
        "sleep",
        waits.append,
    )

    class FlakySession(FakeSession):
        attempts = 0

        def get(
            self,
            url: str,
            timeout: float,
            allow_redirects: bool = False,
        ) -> requests.Response:
            self.attempts += 1
            if self.attempts == 1:
                response = response_for("temporary server error", url)
                response.status_code = 503
                return response
            return response_for(
                product_card("Recovered Book", "recovered-book_1/index.html"),
                url,
            )

    session = FlakySession({})
    products, pages_visited = BooksToScrapeScraper(
        ScraperConfig(max_pages=1),
        session,
    ).scrape()

    assert pages_visited == 1
    assert products[0].title == "Recovered Book"
    assert session.attempts == 2
    assert waits == [1]
