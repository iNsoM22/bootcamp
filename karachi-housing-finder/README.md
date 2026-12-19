# Karachi Housing Finder

A data-cleaning pipeline, SQLite analytics layer, closest-home matcher, and Streamlit web app with honest EDA charts for Karachi property listings.

## Features

- **Repeatable ETL Pipeline** (`housing_service.py` -> `run_housing_etl`)
  - Leaves `data/raw/` untouched while cleaning `23` raw rows into `20` valid homes.
  - Deduplicates `listing_id` (`H101`), standardizes messy neighborhood names (`AREA_MAP`) and attaches `area_id`, drops `price_crore <= 0` (`-2.5` Cr) and IQR outliers above `Q3 + 1.5 * IQR` (`999.0` Cr), and preserves all `4` rows with blank `year_built`.
  - Writes `areas` and `listings` tables into `data/cleaned/karachi_housing.db` (`if_exists="replace"`) and logs metrics to `data/cleaned/quality_report.json`.
- **SQLite Joins & `HAVING`** (`housing_service.py`)
  - `query_all_listings`: `INNER JOIN` of `listings` and `areas`.
  - `query_area_summary`: `GROUP BY` with parameterized `HAVING COUNT(l.listing_id) >= ?`.
  - `query_empty_areas`: `LEFT JOIN ... WHERE l.listing_id IS NULL` (identifies `Bahria Town`).
- **Closest Home Matcher** (`housing_service.py` -> `find_similar_homes`)
  - Min-max scales `bedrooms`, `sqft`, and `price_crore` onto `0..1`, applies the same scale to the buyer's target specs, ranks top matches by Euclidean distance converted to a `0–100%` `match_pct`, and includes a derived `price_per_sqft` (`price_crore * 10_000_000 / sqft`) column.
- **Streamlit UI & Honest Charts** (`app.py`)
  - Interactive home matcher, SQL neighborhood explorer, ETL audit view, and 3 honest charts (median price by neighborhood, median price by bedrooms, and `sqft` vs `price_crore` scatter plot) with zero-baseline y-axes, bar labels, and plain-English "How to read" captions.

## Setup & Installation

1. Create and activate a virtual environment inside `karachi-housing-finder/`:
   ```bash
   python -m venv .venv
   # PowerShell:
   .venv\Scripts\Activate.ps1
   # Windows Git Bash:
   source .venv/Scripts/activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Run the App

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Run Tests

```bash
pytest -v
```

![pytest verification](./assets/pytest_demo.gif)

All 4 tests in `tests/test_housing.py` use pytest's `tmp_path` fixture (configured via `pytest.ini`) and verify ETL idempotency/quality reporting, SQLite joins/`HAVING`/empty areas, the Euclidean home matcher, and `price_per_sqft` calculation.
