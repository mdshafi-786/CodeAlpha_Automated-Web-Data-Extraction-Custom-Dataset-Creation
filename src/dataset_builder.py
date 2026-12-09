"""Transform raw scraped book records into clean, custom analysis-ready datasets."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


def parse_price_gbp(value: object) -> float | None:
    """Extract numeric GBP price from strings like '£51.77'."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    match = re.search(r"(\d+(?:\.\d+)?)", str(value))
    return float(match.group(1)) if match else None


def classify_price_tier(price: float | None) -> str:
    """Bucket book prices into analysis tiers."""
    if price is None or pd.isna(price):
        return "Unknown"
    if price < 20.0:
        return "Budget (< £20)"
    if price < 40.0:
        return "Mid-Range (£20–£39.99)"
    return "Premium (£40+)"


def build_cleaned_dataset(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Clean types, deduplicate, and engineer analysis features."""
    df = raw_df.copy()

    # Deduplicate by book_url while preserving first occurrence
    if "book_url" in df.columns:
        df = df.drop_duplicates(subset=["book_url"]).reset_index(drop=True)

    df["title"] = df["title"].astype(str).str.strip()
    df["category"] = df["category"].astype(str).str.strip()
    df["price_gbp"] = df["price_raw"].apply(parse_price_gbp)
    df["price_excl_tax_gbp"] = (
        df["price_excl_tax"].apply(parse_price_gbp)
        if "price_excl_tax" in df.columns
        else df["price_gbp"]
    )
    df["tax_gbp"] = (
        df["tax"].apply(parse_price_gbp) if "tax" in df.columns else 0.0
    )

    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(0).astype(int)
    df["stock_quantity"] = (
        pd.to_numeric(df.get("stock_quantity"), errors="coerce")
        .fillna(0)
        .astype(int)
    )
    df["in_stock"] = df["availability_raw"].astype(str).str.contains(
        "in stock", case=False, na=False
    )
    df["num_reviews"] = (
        pd.to_numeric(df.get("num_reviews"), errors="coerce")
        .fillna(0)
        .astype(int)
    )

    # Feature engineering for downstream analysis
    df["price_tier"] = df["price_gbp"].apply(classify_price_tier)
    df["value_score"] = (
        (df["rating"] / df["price_gbp"].replace(0, pd.NA)) * 10
    ).round(3)
    df["title_word_count"] = df["title"].str.split().str.len()
    df["description"] = df.get("description", pd.Series("", index=df.index)).fillna("")
    df["has_description"] = df["description"].astype(str).str.len() > 0

    ordered_cols = [
        "upc",
        "title",
        "category",
        "price_gbp",
        "price_excl_tax_gbp",
        "tax_gbp",
        "price_tier",
        "rating",
        "rating_text",
        "value_score",
        "in_stock",
        "stock_quantity",
        "num_reviews",
        "title_word_count",
        "has_description",
        "description",
        "book_url",
        "image_url",
    ]
    existing_cols = [c for c in ordered_cols if c in df.columns]
    return df[existing_cols]


def build_category_summary(cleaned_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate pricing, rating, and inventory metrics per book category."""
    summary = (
        cleaned_df.groupby("category", as_index=False)
        .agg(
            book_count=("title", "count"),
            avg_price_gbp=("price_gbp", "mean"),
            min_price_gbp=("price_gbp", "min"),
            max_price_gbp=("price_gbp", "max"),
            avg_rating=("rating", "mean"),
            five_star_count=("rating", lambda s: int((s == 5).sum())),
            total_stock=("stock_quantity", "sum"),
        )
        .sort_values(by=["book_count", "avg_rating"], ascending=[False, False])
        .reset_index(drop=True)
    )
    summary["avg_price_gbp"] = summary["avg_price_gbp"].round(2)
    summary["avg_rating"] = summary["avg_rating"].round(2)
    return summary


def build_top_rated_affordable(
    cleaned_df: pd.DataFrame, min_rating: int = 4, max_price_gbp: float = 25.0
) -> pd.DataFrame:
    """Create a curated subset of highly rated, budget-friendly books."""
    filtered = cleaned_df[
        (cleaned_df["rating"] >= min_rating)
        & (cleaned_df["price_gbp"] <= max_price_gbp)
        & (cleaned_df["in_stock"])
    ].copy()
    return filtered.sort_values(
        by=["rating", "value_score", "price_gbp"],
        ascending=[False, False, True],
    ).reset_index(drop=True)


def generate_custom_datasets(raw_csv_path: Path, output_dir: Path) -> dict[str, Path]:
    """Read raw CSV and write cleaned, category summary, and curated datasets."""
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_df = pd.read_csv(raw_csv_path, encoding="utf-8-sig")

    cleaned_df = build_cleaned_dataset(raw_df)
    category_df = build_category_summary(cleaned_df)
    top_affordable_df = build_top_rated_affordable(cleaned_df)

    cleaned_path = output_dir / "books_cleaned.csv"
    category_path = output_dir / "category_summary.csv"
    top_affordable_path = output_dir / "top_rated_affordable_books.csv"

    cleaned_df.to_csv(cleaned_path, index=False, encoding="utf-8-sig")
    category_df.to_csv(category_path, index=False, encoding="utf-8-sig")
    top_affordable_df.to_csv(top_affordable_path, index=False, encoding="utf-8-sig")

    return {
        "cleaned": cleaned_path,
        "category_summary": category_path,
        "top_rated_affordable": top_affordable_path,
    }
