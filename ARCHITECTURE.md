# Project Architecture

This document describes the architecture, data flow, module responsibilities, and design decisions for the **Automated Web Data Extraction and Custom Dataset Creation** pipeline targeting [`https://books.toscrape.com/`](https://books.toscrape.com/).

## 1. High-Level System Architecture

```mermaid
flowchart LR
    Target["books.toscrape.com (50 Categories, 1000 Books)"]
    CLI["main.py (CLI Entrypoint)"]
    Scraper["src/scraper.py (Requests + BeautifulSoup + lxml)"]
    RawOut["Raw Storage (data/raw_books.csv, raw_books.json)"]
    Builder["src/dataset_builder.py (pandas Cleaning & Feature Engineering)"]
    CleanOut["data/books_cleaned.csv (1000 Typed Records)"]
    CatOut["data/category_summary.csv (50 Category Aggregations)"]
    TopOut["data/top_rated_affordable_books.csv (114 Curated Books)"]

    CLI --> Scraper
    Target -->|"HTTP GET + Retry Pool"| Scraper
    Scraper --> RawOut
    RawOut --> Builder
    CLI -->|"--skip-scrape"| Builder
    Builder --> CleanOut
    Builder --> CatOut
    Builder --> TopOut
```

## 2. End-to-End Pipeline Flow

```mermaid
flowchart TD
    Start["Start: main.py"] --> CheckFlag{"--skip-scrape?"}
    CheckFlag -->|"No"| InitSession["build_session() with HTTPAdapter Retries"]
    InitSession --> FetchHome["Fetch Home Page & parse_categories()"]
    FetchHome --> LoopCat["Iterate 50 Categories & Follow li.next Pagination"]
    LoopCat --> DetailsFlag{"--no-details?"}
    DetailsFlag -->|"No"| ThreadPool["ThreadPoolExecutor: Fetch Detail Pages & parse_detail_page()"]
    DetailsFlag -->|"Yes"| SaveRaw["save_raw_dataset() -> raw_books.csv & raw_books.json"]
    ThreadPool --> SaveRaw
    CheckFlag -->|"Yes"| LoadRaw["Load existing data/raw_books.csv"]
    SaveRaw --> Clean["build_cleaned_dataset(): Deduplicate, Cast Types, Engineer Features"]
    LoadRaw --> Clean
    Clean --> ExportClean["Write data/books_cleaned.csv"]
    Clean --> AggCat["build_category_summary() -> data/category_summary.csv"]
    Clean --> FilterTop["build_top_rated_affordable() -> data/top_rated_affordable_books.csv"]
    ExportClean --> Done["Print Summary Metrics"]
    AggCat --> Done
    FilterTop --> Done
```

## 3. Module Responsibilities

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **CLI Orchestrator** | `main.py` | Parses CLI flags (`--output-dir`, `--skip-scrape`, `--no-details`, `--workers`), configures logging, coordinates scraping and dataset building, and prints run metrics. |
| **Web Scraper** | `src/scraper.py` | Manages resilient HTTP connections (`requests.Session` + `urllib3.util.retry.Retry`), parses category navigation, handles pagination via `urllib.parse.urljoin`, and concurrently enriches `BookRecord` dataclasses from detail pages using `ThreadPoolExecutor`. |
| **Dataset Builder** | `src/dataset_builder.py` | Cleans raw strings into numeric/boolean types, deduplicates on `book_url`, computes engineered features (`price_tier`, `value_score`, `title_word_count`, `has_description`), and produces custom analytical tables. |
| **Offline Test Suite** | `tests/test_pipeline.py` | Validates HTML parsing (`parse_categories`, `parse_listing_page`, `parse_detail_page`) and dataset transformations using static HTML/DataFrame fixtures with zero network dependency. |
| **CI Workflow** | `.github/workflows/ci.yml` | Automatically installs dependencies and runs `unittest` on every push or pull request to `main`/`master`. |

## 4. Resilience & Performance Design

- **Connection Pooling & Retries:** `build_session()` configures `HTTPAdapter(pool_connections=..., pool_maxsize=...)` and retries transient `429`, `500`, `502`, `503`, and `504` responses with exponential backoff (`backoff_factor=0.4`).
- **Concurrent Detail Enrichment:** Detail-page scraping is I/O-bound; `scrape_all_books()` uses a `ThreadPoolExecutor` (default `12` workers) and sorts the final records deterministically by `(category, title)`.
- **Decoupled Stages:** Raw extraction (`data/raw_books.csv`) is persisted separately from transformation (`src/dataset_builder.py`), allowing rapid iteration on custom datasets via `--skip-scrape` without re-hitting the target website.

## 5. Dataset Lineage

1. **Raw Layer (`data/raw_books.csv`, `data/raw_books.json`)**: Faithful snapshot of scraped strings (`price_raw`, `availability_raw`, `rating_text`, `upc`, `description`, URLs).
2. **Cleaned Layer (`data/books_cleaned.csv`)**: Standardized schema with typed numeric prices, stock quantities, and derived analytical columns.
3. **Analytical / Curated Layer**:
   - `data/category_summary.csv`: Group-by category KPIs (`book_count`, `avg_price_gbp`, `min_price_gbp`, `max_price_gbp`, `avg_rating`, `five_star_count`, `total_stock`).
   - `data/top_rated_affordable_books.csv`: Filtered recommendation subset (`rating >= 4`, `price_gbp <= 25.00`, `in_stock == True`) ranked by rating, `value_score`, and price.
