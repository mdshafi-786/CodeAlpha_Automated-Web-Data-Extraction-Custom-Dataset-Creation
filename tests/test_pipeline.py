"""Offline unit tests for HTML parsing and custom dataset creation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from src.dataset_builder import (
    build_category_summary,
    build_cleaned_dataset,
    build_top_rated_affordable,
    parse_price_gbp,
)
from src.scraper import (
    BookRecord,
    parse_categories,
    parse_detail_page,
    parse_listing_page,
)

SAMPLE_HOME_HTML = """
<html><body>
  <ul class="nav nav-list">
    <li><a href="catalogue/category/books_1/index.html">Books</a>
      <ul>
        <li><a href="catalogue/category/books/travel_2/index.html">Travel</a></li>
        <li><a href="catalogue/category/books/mystery_3/index.html">Mystery</a></li>
      </ul>
    </li>
  </ul>
</body></html>
"""

SAMPLE_LISTING_HTML = """
<html><body>
  <article class="product_pod">
    <div class="image_container">
      <a href="../../a-light-in-the-attic_1000/index.html">
        <img src="../../../../media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg" alt="A Light in the Attic" />
      </a>
    </div>
    <p class="star-rating Three"></p>
    <h3><a href="../../a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the ...</a></h3>
    <p class="price_color">£51.77</p>
    <p class="instock availability">In stock</p>
  </article>
  <ul class="pager">
    <li class="next"><a href="page-2.html">next</a></li>
  </ul>
</body></html>
"""

SAMPLE_DETAIL_HTML = """
<html><body>
  <div id="product_description"></div>
  <p>It's hard to imagine a world without A Light in the Attic.</p>
  <table class="table table-striped">
    <tr><th>UPC</th><td>a897fe39b1053632</td></tr>
    <tr><th>Price (excl. tax)</th><td>£51.77</td></tr>
    <tr><th>Price (incl. tax)</th><td>£51.77</td></tr>
    <tr><th>Tax</th><td>£0.00</td></tr>
    <tr><th>Availability</th><td>In stock (22 available)</td></tr>
    <tr><th>Number of reviews</th><td>0</td></tr>
  </table>
</body></html>
"""


class TestScraperAndDatasetBuilder(unittest.TestCase):
    def test_parse_categories(self) -> None:
        soup = BeautifulSoup(SAMPLE_HOME_HTML, "lxml")
        cats = parse_categories(soup, base_url="https://books.toscrape.com/")
        self.assertEqual(
            cats,
            [
                ("Travel", "https://books.toscrape.com/catalogue/category/books/travel_2/index.html"),
                ("Mystery", "https://books.toscrape.com/catalogue/category/books/mystery_3/index.html"),
            ],
        )

    def test_parse_listing_and_detail(self) -> None:
        page_url = "https://books.toscrape.com/catalogue/category/books/poetry_23/index.html"
        soup = BeautifulSoup(SAMPLE_LISTING_HTML, "lxml")
        records, next_url = parse_listing_page(soup, page_url=page_url, category="Poetry")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].title, "A Light in the Attic")
        self.assertEqual(records[0].rating, 3)
        self.assertEqual(
            next_url,
            "https://books.toscrape.com/catalogue/category/books/poetry_23/page-2.html",
        )

        detail_soup = BeautifulSoup(SAMPLE_DETAIL_HTML, "lxml")
        enriched = parse_detail_page(detail_soup, records[0])
        self.assertEqual(enriched.upc, "a897fe39b1053632")
        self.assertEqual(enriched.stock_quantity, 22)
        self.assertIn("A Light in the Attic", enriched.description)

    def test_dataset_builder_pipeline(self) -> None:
        self.assertEqual(parse_price_gbp("£19.99"), 19.99)
        raw_df = pd.DataFrame(
            [
                {
                    "upc": "u1",
                    "title": "Budget Gem",
                    "category": "Mystery",
                    "price_raw": "£12.50",
                    "price_excl_tax": "£12.50",
                    "tax": "£0.00",
                    "rating": 5,
                    "rating_text": "Five",
                    "availability_raw": "In stock (10 available)",
                    "stock_quantity": 10,
                    "num_reviews": 0,
                    "description": "Great mystery.",
                    "book_url": "https://books.toscrape.com/b1",
                    "image_url": "https://books.toscrape.com/i1.jpg",
                },
                {
                    "upc": "u2",
                    "title": "Expensive Tome",
                    "category": "Mystery",
                    "price_raw": "£45.00",
                    "price_excl_tax": "£45.00",
                    "tax": "£0.00",
                    "rating": 3,
                    "rating_text": "Three",
                    "availability_raw": "In stock (5 available)",
                    "stock_quantity": 5,
                    "num_reviews": 0,
                    "description": "",
                    "book_url": "https://books.toscrape.com/b2",
                    "image_url": "https://books.toscrape.com/i2.jpg",
                },
            ]
        )

        cleaned = build_cleaned_dataset(raw_df)
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(cleaned.loc[0, "price_tier"], "Budget (< £20)")
        self.assertEqual(cleaned.loc[1, "price_tier"], "Premium (£40+)")

        summary = build_category_summary(cleaned)
        self.assertEqual(int(summary.loc[0, "book_count"]), 2)
        self.assertEqual(int(summary.loc[0, "total_stock"]), 15)

        top = build_top_rated_affordable(cleaned, min_rating=4, max_price_gbp=25.0)
        self.assertEqual(list(top["title"]), ["Budget Gem"])


if __name__ == "__main__":
    unittest.main()
