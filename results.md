# Extracted Dataset Results & Analysis Summary

Target URL: [https://books.toscrape.com/](https://books.toscrape.com/)

## Generated Dataset Files (in `data/`)

- `data/raw_books.csv` — Raw scraped records (1,000 books)
- `data/raw_books.json` — Raw scraped records in JSON format
- `data/books_cleaned.csv` — Cleaned dataset with typed fields and engineered features
- `data/category_summary.csv` — Per-category pricing, rating, and stock aggregations (50 categories)
- `data/top_rated_affordable_books.csv` — Curated subset of 114 in-stock books (`rating >= 4`, `price_gbp <= 25.00`)

## 1. Overall Metrics (`books_cleaned.csv`)

- **Total books extracted:** 1,000
- **Total categories:** 50
- **Price range (GBP):** £10.00 – £59.99 (Average: £35.07)
- **Average rating:** 2.92 / 5
- **Total stock units:** 8,585

### Price Tier Distribution

| Price Tier | Book Count |
| :--- | :---: |
| Premium (£40+) | 403 |
| Mid-Range (£20–£39.99) | 401 |
| Budget (< £20) | 196 |

### Rating Distribution

| Rating (Stars) | Book Count |
| :---: | :---: |
| 1 | 226 |
| 2 | 196 |
| 3 | 203 |
| 4 | 179 |
| 5 | 196 |

## 2. Top 10 Categories by Book Count (`category_summary.csv`)

| Category | Books | Avg Price (£) | Min (£) | Max (£) | Avg Rating | 5-Star Count | Total Stock |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Default | 152 | 34.39 | 10.23 | 58.87 | 2.84 | 29 | 1,345 |
| Nonfiction | 110 | 34.26 | 11.68 | 59.90 | 2.88 | 20 | 975 |
| Sequential Art | 75 | 34.57 | 10.16 | 57.62 | 2.97 | 12 | 686 |
| Add a comment | 67 | 35.80 | 10.02 | 59.15 | 2.76 | 8 | 516 |
| Fiction | 65 | 36.07 | 10.60 | 59.98 | 3.18 | 17 | 588 |
| Young Adult | 54 | 35.45 | 10.00 | 58.14 | 3.30 | 15 | 464 |
| Fantasy | 48 | 39.59 | 12.16 | 58.75 | 3.08 | 10 | 372 |
| Romance | 35 | 33.93 | 11.10 | 59.99 | 2.63 | 4 | 269 |
| Mystery | 32 | 31.72 | 10.69 | 59.48 | 2.94 | 5 | 290 |
| Food and Drink | 30 | 31.41 | 11.05 | 59.92 | 2.90 | 7 | 319 |

## 3. Top 10 Rated & Affordable Books (`top_rated_affordable_books.csv`)

| Title | Category | Price (£) | Rating | Value Score | Stock |
| :--- | :--- | :---: | :---: | :---: | :---: |
| An Abundance of Katherines | Young Adult | 10.00 | 5 | 5.000 | 5 |
| Greek Mythic History | Default | 10.23 | 5 | 4.888 | 14 |
| The Power Greens Cookbook: 140 Delicious Superfood Recipes | Food and Drink | 11.05 | 5 | 4.525 | 5 |
| Dear Mr. Knightley | Fiction | 11.21 | 5 | 4.460 | 14 |
| The Darkest Corners | Young Adult | 11.33 | 5 | 4.413 | 5 |
| Naturally Lean: 125 Nourishing Gluten-Free, Plant-Based Recipes--All Under 300 Calories | Food and Drink | 11.38 | 5 | 4.394 | 7 |
| Fruits Basket, Vol. 2 (Fruits Basket #2) | Sequential Art | 11.64 | 5 | 4.296 | 2 |
| Old School (Diary of a Wimpy Kid #10) | Humor | 11.83 | 5 | 4.227 | 14 |
| Superman Vol. 1: Before Truth (Superman by Gene Luen Yang #1) | Sequential Art | 11.89 | 5 | 4.205 | 14 |
| Every Heart a Doorway (Every Heart A Doorway #1) | Fantasy | 12.16 | 5 | 4.112 | 7 |
