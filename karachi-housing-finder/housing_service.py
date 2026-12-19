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


def _run_query(db_path: Path, sql: str, params: tuple = ()) -> pd.DataFrame:
    """Execute a read-only parameterized SQLite query and return a DataFrame."""
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def query_all_listings(db_path: Path) -> pd.DataFrame:
    """Return all clean listings joined with neighborhood zone from SQLite."""
    sql = """
        SELECT
            l.listing_id,
            l.title,
            a.area_name,
            a.zone,
            l.bedrooms,
            l.baths,
            l.sqft,
            l.price_crore,
            l.year_built
        FROM listings l
        INNER JOIN areas a ON l.area_id = a.area_id
        ORDER BY l.listing_id ASC
    """
    return _run_query(db_path, sql)


def query_area_summary(db_path: Path, min_listings: int = 1) -> pd.DataFrame:
    """Summarize listing count, average price, and average sqft per area with parameterized HAVING."""
    sql = """
        SELECT
            a.area_name,
            a.zone,
            COUNT(l.listing_id) AS listing_count,
            ROUND(AVG(l.price_crore), 2) AS avg_price_crore,
            ROUND(AVG(l.sqft), 0) AS avg_sqft
        FROM listings l
        INNER JOIN areas a ON l.area_id = a.area_id
        GROUP BY a.area_name, a.zone
        HAVING COUNT(l.listing_id) >= ?
        ORDER BY avg_price_crore DESC
    """
    return _run_query(db_path, sql, params=(min_listings,))


def query_empty_areas(db_path: Path) -> pd.DataFrame:
    """Return neighborhoods from areas that currently have zero listings."""
    sql = """
        SELECT
            a.area_id,
            a.area_name,
            a.zone
        FROM areas a
        LEFT JOIN listings l ON a.area_id = l.area_id
        WHERE l.listing_id IS NULL
        ORDER BY a.area_id ASC
    """
    return _run_query(db_path, sql)


PKR_PER_CRORE = 10_000_000


def _compute_price_per_sqft(df: pd.DataFrame) -> pd.Series:
    """Calculate derived PKR price per sq ft (`price_crore * 10_000_000 / sqft`)."""
    safe_sqft = df["sqft"].replace(0, np.nan)
    return (df["price_crore"] * PKR_PER_CRORE / safe_sqft).round(2)


def find_similar_homes(
    listings_df: pd.DataFrame,
    target_bedrooms: int,
    target_sqft: int,
    target_price_crore: float,
    top_n: int = 5,
) -> pd.DataFrame:
    """Rank the closest matching Karachi homes by [bedrooms, sqft, price_crore].

    Uses min-max scaling (0..1) and Euclidean distance converted into a 0..100% match score,
    and attaches the derived `price_per_sqft` comparison column.
    """
    ranked = listings_df.copy()
    if ranked.empty:
        ranked["price_per_sqft"] = pd.Series(dtype="float64")
        ranked["match_pct"] = pd.Series(dtype="float64")
        return ranked

    raw_matrix = ranked[MATCH_FEATURE_COLS].to_numpy(dtype=np.float64)
    col_min = raw_matrix.min(axis=0)
    col_max = raw_matrix.max(axis=0)
    safe_span = np.where(col_max - col_min == 0, 1.0, col_max - col_min)

    norm_matrix = (raw_matrix - col_min) / safe_span
    target_raw = np.array(
        [float(target_bedrooms), float(target_sqft), float(target_price_crore)],
        dtype=np.float64,
    )
    target_norm = (target_raw - col_min) / safe_span

    distances = np.linalg.norm(norm_matrix - target_norm, axis=1)
    max_dist = float(np.sqrt(len(MATCH_FEATURE_COLS)))
    ranked["price_per_sqft"] = _compute_price_per_sqft(ranked)
    ranked["match_pct"] = np.round(np.clip(1.0 - distances / max_dist, 0.0, 1.0) * 100.0, 1)

    return ranked.sort_values("match_pct", ascending=False).head(top_n).reset_index(drop=True)
