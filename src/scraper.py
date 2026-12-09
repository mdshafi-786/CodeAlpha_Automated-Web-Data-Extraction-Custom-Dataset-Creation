"""Web scraper for https://books.toscrape.com/ using Requests and BeautifulSoup."""

from __future__ import annotations

import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://books.toscrape.com/"
RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}

logger = logging.getLogger(__name__)


@dataclass
class BookRecord:
    """Raw extracted book record."""

    title: str
    category: str
    price_raw: str
    rating_text: str
    rating: int
    availability_raw: str
    book_url: str
    image_url: str
    upc: str = ""
    price_excl_tax: str = ""
    price_incl_tax: str = ""
    tax: str = ""
    stock_quantity: int | None = None
    num_reviews: int | None = None
    description: str = ""


def build_session(pool_maxsize: int = 20) -> requests.Session:
    """Create a requests.Session with retries and connection pooling."""
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "CodeAlpha-BookScraper/1.0"
            )
        }
    )
    retry = Retry(
        total=3,
        backoff_factor=0.4,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=pool_maxsize,
        pool_maxsize=pool_maxsize,
    )
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def fetch_soup(session: requests.Session, url: str, timeout: int = 20) -> BeautifulSoup:
    """Fetch a URL and return a BeautifulSoup document parsed with lxml."""
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    response.encoding = "utf-8"
    return BeautifulSoup(response.text, "lxml")


def parse_categories(home_soup: BeautifulSoup, base_url: str = BASE_URL) -> list[tuple[str, str]]:
    """Extract (category_name, category_url) pairs from the sidebar."""
    categories: list[tuple[str, str]] = []
    for link in home_soup.select("ul.nav-list ul li a"):
        name = link.get_text(strip=True)
        href = link.get("href", "")
        if name and href:
            categories.append((name, urljoin(base_url, href)))
    return categories


def parse_listing_page(
    soup: BeautifulSoup, page_url: str, category: str
) -> tuple[list[BookRecord], str | None]:
    """Parse all book cards on a listing page and return (records, next_page_url)."""
    records: list[BookRecord] = []
    for pod in soup.select("article.product_pod"):
        title_tag = pod.select_one("h3 a")
        if title_tag is None:
            continue

        title = title_tag.get("title") or title_tag.get_text(strip=True)
        book_url = urljoin(page_url, title_tag.get("href", ""))

        img_tag = pod.select_one("div.image_container img")
        image_url = urljoin(page_url, img_tag.get("src", "")) if img_tag else ""

        price_tag = pod.select_one("p.price_color")
        price_raw = price_tag.get_text(strip=True) if price_tag else ""

        rating_tag = pod.select_one("p.star-rating")
        rating_classes = rating_tag.get("class", []) if rating_tag else []
        rating_text = next((c for c in rating_classes if c in RATING_MAP), "Unknown")
        rating = RATING_MAP.get(rating_text, 0)

        avail_tag = pod.select_one("p.instock.availability")
        availability_raw = avail_tag.get_text(" ", strip=True) if avail_tag else ""

        records.append(
            BookRecord(
                title=title.strip(),
                category=category,
                price_raw=price_raw,
                rating_text=rating_text,
                rating=rating,
                availability_raw=availability_raw,
                book_url=book_url,
                image_url=image_url,
            )
        )

    next_link = soup.select_one("li.next a")
    next_url = urljoin(page_url, next_link["href"]) if next_link and next_link.get("href") else None
    return records, next_url


def parse_detail_page(soup: BeautifulSoup, record: BookRecord) -> BookRecord:
    """Enrich a BookRecord with metadata from its product detail page."""
    table_data: dict[str, str] = {}
    for row in soup.select("table.table-striped tr"):
        th = row.select_one("th")
        td = row.select_one("td")
        if th and td:
            table_data[th.get_text(strip=True)] = td.get_text(strip=True)

    record.upc = table_data.get("UPC", "")
    record.price_excl_tax = table_data.get("Price (excl. tax)", "")
    record.price_incl_tax = table_data.get("Price (incl. tax)", "")
    record.tax = table_data.get("Tax", "")

    avail_detail = table_data.get("Availability", record.availability_raw)
    record.availability_raw = avail_detail
    stock_match = re.search(r"(\d+)\s+available", avail_detail)
    if stock_match:
        record.stock_quantity = int(stock_match.group(1))
    elif "in stock" in avail_detail.lower():
        record.stock_quantity = 1
    else:
        record.stock_quantity = 0

    reviews_raw = table_data.get("Number of reviews", "")
    record.num_reviews = int(reviews_raw) if reviews_raw.isdigit() else 0

    desc_header = soup.select_one("#product_description")
    if desc_header:
        desc_p = desc_header.find_next_sibling("p")
        if desc_p:
            record.description = desc_p.get_text(" ", strip=True)

    return record


def scrape_all_books(
    base_url: str = BASE_URL,
    include_details: bool = True,
    max_workers: int = 12,
) -> list[BookRecord]:
    """Scrape all categories and paginated pages from books.toscrape.com."""
    session = build_session(pool_maxsize=max(16, max_workers + 4))
    home_soup = fetch_soup(session, base_url)
    categories = parse_categories(home_soup, base_url=base_url)
    logger.info("Discovered %d categories on %s", len(categories), base_url)

    all_records: list[BookRecord] = []
    for category_name, category_url in categories:
        next_url: str | None = category_url
        while next_url:
            page_soup = fetch_soup(session, next_url)
            page_records, next_url = parse_listing_page(page_soup, next_url, category_name)
            all_records.extend(page_records)

    logger.info("Collected %d book listings across all categories", len(all_records))

    if include_details and all_records:
        logger.info("Fetching detail pages using %d worker threads...", max_workers)

        def _enrich(rec: BookRecord) -> BookRecord:
            detail_soup = fetch_soup(session, rec.book_url)
            return parse_detail_page(detail_soup, rec)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(_enrich, rec) for rec in all_records]
            enriched: list[BookRecord] = []
            for future in as_completed(futures):
                enriched.append(future.result())
        # Restore deterministic ordering by (category, title)
        enriched.sort(key=lambda r: (r.category, r.title))
        all_records = enriched

    return all_records


def save_raw_dataset(records: Iterable[BookRecord], output_dir: Path) -> tuple[Path, Path]:
    """Save raw scraped records to CSV and JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = [asdict(r) for r in records]

    csv_path = output_dir / "raw_books.csv"
    json_path = output_dir / "raw_books.json"

    pd.DataFrame(rows).to_csv(csv_path, index=False, encoding="utf-8-sig")
    json_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    return csv_path, json_path
