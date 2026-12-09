"""CLI entrypoint for automated web data extraction and custom dataset creation."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

from src.dataset_builder import generate_custom_datasets
from src.scraper import save_raw_dataset, scrape_all_books

DEFAULT_DATA_DIR = Path("data")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape https://books.toscrape.com/ and build custom datasets."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory where raw and custom datasets will be saved (default: data).",
    )
    parser.add_argument(
        "--skip-scrape",
        action="store_true",
        help="Skip web scraping and rebuild custom datasets from existing raw_books.csv.",
    )
    parser.add_argument(
        "--no-details",
        action="store_true",
        help="Scrape only listing pages without fetching individual book detail pages.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=12,
        help="Number of concurrent worker threads for detail-page fetching (default: 12).",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    args = parse_args()
    output_dir: Path = args.output_dir
    raw_csv_path = output_dir / "raw_books.csv"

    if not args.skip_scrape:
        records = scrape_all_books(
            include_details=not args.no_details,
            max_workers=args.workers,
        )
        raw_csv_path, raw_json_path = save_raw_dataset(records, output_dir)
        logging.info("Saved raw datasets: %s, %s", raw_csv_path, raw_json_path)
    elif not raw_csv_path.exists():
        raise FileNotFoundError(
            f"--skip-scrape was set, but {raw_csv_path} does not exist."
        )

    outputs = generate_custom_datasets(raw_csv_path, output_dir)
    for label, path in outputs.items():
        logging.info("Generated %-22s -> %s", label, path)

    cleaned = pd.read_csv(outputs["cleaned"], encoding="utf-8-sig")
    summary = pd.read_csv(outputs["category_summary"], encoding="utf-8-sig")
    top_affordable = pd.read_csv(outputs["top_rated_affordable"], encoding="utf-8-sig")

    print("\n=== Dataset Summary ===")
    print(f"Total books extracted     : {len(cleaned)}")
    print(f"Total categories          : {len(summary)}")
    print(f"Average price (GBP)       : £{cleaned['price_gbp'].mean():.2f}")
    print(
        f"Price range (GBP)         : £{cleaned['price_gbp'].min():.2f} - £{cleaned['price_gbp'].max():.2f}"
    )
    print(f"Average rating (1-5)      : {cleaned['rating'].mean():.2f}")
    print(f"Total stock units         : {int(cleaned['stock_quantity'].sum())}")
    print(f"Top-rated affordable books: {len(top_affordable)} (rating >= 4, price <= £25)")


if __name__ == "__main__":
    main()
