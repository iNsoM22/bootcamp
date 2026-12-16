"""Karachi Housing Finder data service: ETL pipeline, SQLite queries, and home matcher."""

import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

# Use this mapping in Task 1 to standardize messy raw neighborhood strings
AREA_MAP = {
    "dha phase 6": "DHA Phase 6",
    "dha-6": "DHA Phase 6",
    "clifton": "Clifton",
    "pechs": "PECHS",
    "gulshan-e-iqbal": "Gulshan-e-Iqbal",
    "gulshan": "Gulshan-e-Iqbal",
    "north nazimabad": "North Nazimabad",
    "bahria town": "Bahria Town",
}

MATCH_FEATURE_COLS = ["bedrooms", "sqft", "price_crore"]
CLEAN_LISTING_COLS = [
    "listing_id",
    "title",
    "area_id",
    "area_name",
    "bedrooms",
    "baths",
    "sqft",
    "price_crore",
    "year_built",
]


def run_housing_etl(
    areas_df: pd.DataFrame,
    raw_listings_df: pd.DataFrame,
    db_path: Path,
) -> tuple[pd.DataFrame, dict]:
    """Run an idempotent ETL pipeline from raw DataFrames into SQLite + quality_report.json."""
    clean = raw_listings_df.copy()
    report: dict[str, int] = {"raw_listings": len(raw_listings_df)}

    before_dedup = len(clean)
    clean = clean.drop_duplicates(subset=["listing_id"], keep="first")
    report["duplicates_removed"] = before_dedup - len(clean)

    clean["area_name"] = (
        clean["area_raw"].astype(str).str.strip().str.lower().map(AREA_MAP)
    )
    area_lookup = dict(zip(areas_df["area_name"], areas_df["area_id"]))
    clean["area_id"] = clean["area_name"].map(area_lookup)

    before_neg = len(clean)
    clean = clean[clean["price_crore"] > 0]
    report["negative_prices_dropped"] = before_neg - len(clean)

    q1 = clean["price_crore"].quantile(0.25)
    q3 = clean["price_crore"].quantile(0.75)
    upper_limit = q3 + 1.5 * (q3 - q1)
    before_outliers = len(clean)
    clean = clean[clean["price_crore"] <= upper_limit]
    report["outlier_prices_dropped"] = before_outliers - len(clean)

    report["missing_year_built_kept"] = int(clean["year_built"].isna().sum())
    clean = clean[CLEAN_LISTING_COLS].reset_index(drop=True)
    report["clean_listings"] = len(clean)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        areas_df.to_sql("areas", conn, if_exists="replace", index=False)
        clean.to_sql("listings", conn, if_exists="replace", index=False)

    report_path = db_path.parent / "quality_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return clean, report


def query_all_listings(db_path: Path) -> pd.DataFrame:
    """Task 2a: Return all clean listings joined with neighborhood `zone` from SQLite."""
    # TODO (Task 2a): INNER JOIN listings l + areas a ON l.area_id = a.area_id
    # Hint:
    #   Select l.listing_id, l.title, a.area_name, a.zone, l.bedrooms, l.baths, l.sqft, l.price_crore, l.year_built
    #   Order by l.listing_id ASC and return pd.read_sql_query(sql, conn).
    raise NotImplementedError("Task 2a: Implement query_all_listings() in housing_service.py")


def query_area_summary(db_path: Path, min_listings: int = 1) -> pd.DataFrame:
    """Task 2b: INNER JOIN + GROUP BY + parameterized HAVING COUNT(l.listing_id) >= ?."""
    # TODO (Task 2b): Summarize listings count, ROUND(AVG(l.price_crore), 2), and ROUND(AVG(l.sqft), 0) per area
    # Hint:
    #   GROUP BY a.area_name, a.zone
    #   HAVING COUNT(l.listing_id) >= ?   (pass params=(min_listings,) — never f-strings!)
    #   ORDER BY avg_price_crore DESC
    raise NotImplementedError("Task 2b: Implement query_area_summary() in housing_service.py")


def query_empty_areas(db_path: Path) -> pd.DataFrame:
    """Task 2c: LEFT JOIN + WHERE l.listing_id IS NULL to find areas with zero listings."""
    # TODO (Task 2c): Find neighborhoods in LEFT table (`areas a`) with NO matching rows in `listings l`
    # Hint:
    #   FROM areas a LEFT JOIN listings l ON a.area_id = l.area_id WHERE l.listing_id IS NULL;
    #   Should return Bahria Town!
    raise NotImplementedError("Task 2c: Implement query_empty_areas() in housing_service.py")


def find_similar_homes(
    listings_df: pd.DataFrame,
    target_bedrooms: int,
    target_sqft: int,
    target_price_crore: float,
    top_n: int = 5,
) -> pd.DataFrame:
    """
    Task 3: Rank the closest matching Karachi homes by [bedrooms, sqft, price_crore].
    Uses min-max scaling (0..1) + Euclidean distance (`np.linalg.norm(home_vec - target_vec)`).
    """
    # TODO (Task 3): Implement min-max scaling + Euclidean distance matching
    # Hints:
    #   1. Convert MATCH_FEATURE_COLS to a 2D float NumPy array:
    #        raw_matrix = listings_df[MATCH_FEATURE_COLS].to_numpy(dtype=np.float64)
    #   2. Min-max scale columns to 0..1:
    #        col_min = raw_matrix.min(axis=0)
    #        col_max = raw_matrix.max(axis=0)
    #        safe_span = np.where(col_max - col_min == 0, 1.0, col_max - col_min)
    #        norm_matrix = (raw_matrix - col_min) / safe_span
    #   3. Scale target vector with the EXACT same col_min and safe_span:
    #        target_raw = np.array([float(target_bedrooms), float(target_sqft), float(target_price_crore)])
    #        target_norm = (target_raw - col_min) / safe_span
    #   4. Compute distance per home: dist = float(np.linalg.norm(norm_matrix[i] - target_norm))
    #   5. Convert distance to 0..100% match score:
    #        max_dist = float(np.sqrt(len(MATCH_FEATURE_COLS)))
    #        match_pct = round(max(0.0, 1.0 - dist / max_dist) * 100, 1)
    #   6. Attach `ranked["match_pct"] = match_scores`, sort descending, return `.head(top_n)`.
    raise NotImplementedError("Task 3: Implement find_similar_homes() in housing_service.py")
