# Automated Web Data Extraction and Custom Dataset Creation Using Python

This project extracts structured book catalog data from [https://books.toscrape.com/](https://books.toscrape.com/) using **Python**, **Requests**, **BeautifulSoup4**, **lxml**, and **pandas**, and transforms the raw scraped data into custom, analysis-ready datasets.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full system architecture, pipeline flowchart, module responsibilities, and dataset lineage.

```text
books.toscrape.com ──▶ src/scraper.py ──▶ data/raw_books.{csv,json} ──▶ src/dataset_builder.py ──▶ books_cleaned.csv
                                                                                                ├──▶ category_summary.csv
                                                                                                └──▶ top_rated_affordable_books.csv
```

## Project Structure

```text
.
├── main.py                         # CLI entrypoint for scraping & dataset generation
├── requirements.txt                # Python dependencies
├── src/
│   ├── __init__.py
│   ├── scraper.py                  # Multi-category & paginated BeautifulSoup scraper
│   └── dataset_builder.py          # Data cleaning, feature engineering & custom exports
├── tests/
│   └── test_pipeline.py            # Offline unit tests for parsing & dataset pipeline
└── data/
    ├── raw_books.csv               # Raw scraped records (1,000 books)
    ├── raw_books.json              # Raw scraped records in JSON format
    ├── books_cleaned.csv           # Cleaned dataset with typed fields & engineered features
    ├── category_summary.csv        # Per-category pricing, rating & stock aggregations
    └── top_rated_affordable_books.csv # Curated subset (rating >= 4, price <= £25, in stock)
```

## Setup & Usage

1. Activate the virtual environment and install dependencies:
   ```powershell
   .\venv\Scripts\pip.exe install -r requirements.txt
   ```
2. Run the full scraping and dataset creation pipeline:
   ```powershell
   .\venv\Scripts\python.exe main.py --workers 16
   ```
   Optional flags:
   - `--skip-scrape`: Rebuild custom datasets from `data/raw_books.csv` without re-scraping.
   - `--no-details`: Scrape only listing pages (skips individual book detail pages).
   - `--output-dir <path>`: Write output files to a custom directory.
3. Run offline unit tests:
   ```powershell
   .\venv\Scripts\python.exe -m unittest discover -s tests -v
   ```

## Extracted Dataset Summary

- **Total books extracted:** 1,000 across 50 categories
- **Price range (GBP):** £10.00 – £59.99 (average: £35.07)
- **Average rating:** 2.92 / 5
- **Total stock units:** 8,585
- **Top-rated affordable subset:** 114 books (`rating >= 4`, `price_gbp <= 25.00`, `in_stock == True`)

See [results.md](results.md) for detailed summary tables.

## Data Dictionary (`data/books_cleaned.csv`)

| Column | Type | Description |
| :--- | :--- | :--- |
| `upc` | string | Unique Universal Product Code from book detail page |
| `title` | string | Full book title |
| `category` | string | Book category from site navigation |
| `price_gbp` | float | Numeric price in GBP (£) |
| `price_excl_tax_gbp` | float | Price excluding tax in GBP (£) |
| `tax_gbp` | float | Tax amount in GBP (£) |
| `price_tier` | string | `Budget (< £20)`, `Mid-Range (£20–£39.99)`, or `Premium (£40+)` |
| `rating` | int | Star rating (1–5) |
| `rating_text` | string | Textual star rating (`One`–`Five`) |
| `value_score` | float | Engineered metric: `(rating / price_gbp) * 10` |
| `in_stock` | bool | Whether the book is currently in stock |
| `stock_quantity` | int | Available units parsed from detail page |
| `num_reviews` | int | Number of reviews |
| `title_word_count` | int | Word count of the book title |
| `has_description` | bool | Whether a product description is present |
| `description` | string | Book synopsis text |
| `book_url` | string | Direct URL to the book's detail page |
| `image_url` | string | Direct URL to the book's cover image |

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
