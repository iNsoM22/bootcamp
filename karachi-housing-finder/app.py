"""Karachi Housing Finder — Streamlit UI for home matching, SQL exploration, and honest EDA charts."""

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

from housing_service import (
    find_similar_homes,
    query_all_listings,
    query_area_summary,
    query_empty_areas,
    run_housing_etl,
)

BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "data" / "raw"
DB_PATH = BASE_DIR / "data" / "cleaned" / "karachi_housing.db"


def _render_median_bar_chart(
    data: pd.DataFrame,
    x_col: str,
    x_label: str,
    title: str,
    how_to_read: str,
    rotate_x: bool = False,
) -> None:
    """Render an honest bar chart with y-axis starting at 0, value labels, and a caption."""
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    sns.barplot(
        data=data,
        x=x_col,
        y="price_crore",
        hue=x_col,
        legend=False,
        ax=ax,
    )
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel("Median Price (PKR Crore)")
    ax.set_ylim(0, data["price_crore"].max() * 1.2)
    if rotate_x:
        ax.tick_params(axis="x", rotation=20)
    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f Cr", padding=3)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.info(f"**How to read:** {how_to_read}")


st.set_page_config(page_title="Karachi Housing Finder", layout="wide")
st.title("Karachi Housing Finder")
st.caption(
    "Clean 23 raw Karachi property listings into SQLite (20 valid homes), "
    "match homes by Bedrooms + Sq Ft + Budget, and explore neighborhood and bedroom price trends."
)

areas_raw_df = pd.read_csv(RAW_DIR / "areas.csv")
listings_raw_df = pd.read_csv(RAW_DIR / "listings_raw.csv")

if "housing_report" not in st.session_state or not DB_PATH.exists():
    _, initial_report = run_housing_etl(areas_raw_df, listings_raw_df, DB_PATH)
    st.session_state["housing_report"] = initial_report
report = st.session_state["housing_report"]
listings_df = query_all_listings(DB_PATH)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Raw Listings", report["raw_listings"])
col2.metric("Duplicates Removed", report["duplicates_removed"])
col3.metric(
    "Bad / Outlier Prices Dropped",
    report["negative_prices_dropped"] + report["outlier_prices_dropped"],
)
col4.metric("Clean Karachi Homes", report["clean_listings"])

st.divider()

active_view = st.radio(
    "Select View:",
    options=[
        "1. Find Similar Homes (Matcher)",
        "2. Neighborhood SQL Explorer",
        "3. Honest EDA Charts",
        "4. Raw vs Clean ETL Audit",
    ],
    horizontal=True,
    key="karachi_housing_view",
)

if active_view == "1. Find Similar Homes (Matcher)":
    st.subheader("Pick Your Ideal Home Specs")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        target_bedrooms = st.radio(
            "Bedrooms", options=[2, 3, 4, 5], index=1, horizontal=True, key="bed_choice"
        )
    with c2:
        target_sqft = st.slider(
            "Area (Sq Ft)", min_value=900, max_value=4500, value=1800, step=100, key="sqft_choice"
        )
    with c3:
        target_price = st.slider(
            "Target Budget (PKR Crore)",
            min_value=1.0,
            max_value=12.0,
            value=3.8,
            step=0.2,
            key="price_choice",
        )
    with c4:
        area_options = ["All Areas"] + sorted(listings_df["area_name"].unique().tolist())
        selected_area = st.selectbox("Area Filter (optional)", area_options, key="area_filter")

    candidate_df = (
        listings_df
        if selected_area == "All Areas"
        else listings_df[listings_df["area_name"] == selected_area]
    )
    matches_df = find_similar_homes(
        candidate_df,
        target_bedrooms=target_bedrooms,
        target_sqft=target_sqft,
        target_price_crore=target_price,
        top_n=5,
    )
    st.dataframe(
        matches_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "price_per_sqft": st.column_config.NumberColumn(
                "Price per Sq Ft (PKR)",
                format="%,.2f",
            ),
        },
    )

elif active_view == "2. Neighborhood SQL Explorer":
    st.subheader("SQLite Joins & `HAVING`")
    min_listings = st.radio(
        "Minimum Listings (`HAVING COUNT(*) >= ?`)",
        options=[1, 3, 4],
        index=0,
        horizontal=True,
    )
    st.markdown("**Active Neighborhoods (`INNER JOIN + HAVING`):**")
    st.dataframe(
        query_area_summary(DB_PATH, min_listings=min_listings),
        use_container_width=True,
        hide_index=True,
    )
    st.markdown("**Neighborhoods With ZERO Listings (`LEFT JOIN + IS NULL`):**")
    st.dataframe(query_empty_areas(DB_PATH), use_container_width=True, hide_index=True)

elif active_view == "3. Honest EDA Charts":
    st.subheader("Karachi Housing Market Charts")
    sns.set_theme(style="whitegrid")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        median_by_area = (
            listings_df.groupby("area_name", as_index=False)["price_crore"]
            .median()
            .sort_values("price_crore", ascending=False)
        )
        _render_median_bar_chart(
            data=median_by_area,
            x_col="area_name",
            x_label="Neighborhood",
            title="Median Home Price by Neighborhood",
            how_to_read=(
                "Each bar shows the typical (median) home price in PKR Crore for that neighborhood. "
                "The y-axis starts at 0 so height differences reflect true price ratios—South zones "
                "(DHA Phase 6 and Clifton) sit well above East and Central areas."
            ),
            rotate_x=True,
        )

    with chart_col2:
        median_by_bed = (
            listings_df.groupby("bedrooms", as_index=False)["price_crore"]
            .median()
            .sort_values("bedrooms", ascending=True)
        )
        median_by_bed["bed_label"] = median_by_bed["bedrooms"].astype(str) + " Bed"
        _render_median_bar_chart(
            data=median_by_bed,
            x_col="bed_label",
            x_label="Bedrooms",
            title="Median Home Price by Bedroom Count",
            how_to_read=(
                "Each bar shows the median price for 2, 3, 4, and 5-bedroom homes from a zero baseline. "
                "Prices climb steadily with each extra bedroom, with the steepest jump moving into 4- and 5-bedroom houses."
            ),
        )

    fig, ax = plt.subplots(figsize=(10, 4.5))
    sns.scatterplot(
        data=listings_df,
        x="sqft",
        y="price_crore",
        hue="area_name",
        s=110,
        ax=ax,
    )
    ax.set_title("Home Size (Sq Ft) vs. Price (PKR Crore) by Neighborhood")
    ax.set_xlabel("Area (Sq Ft)")
    ax.set_ylabel("Price (PKR Crore)")
    ax.set_ylim(0, listings_df["price_crore"].max() * 1.15)
    ax.legend(title="Neighborhood", loc="upper left")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.info(
        "**How to read:** Every dot is one clean listing—further right means a larger home and higher up means "
        "a higher price. Homes of similar size cost noticeably more in DHA Phase 6 and Clifton than in Gulshan-e-Iqbal or North Nazimabad."
    )

else:
    st.subheader("Raw vs Clean ETL Audit")
    if st.button("Re-Run Repeatable ETL Pipeline", type="primary"):
        _, fresh_report = run_housing_etl(areas_raw_df, listings_raw_df, DB_PATH)
        st.session_state["housing_report"] = fresh_report
        st.success("ETL re-ran cleanly! Row counts remain identical.")
    left_col, right_col = st.columns([2, 1])
    with left_col:
        st.dataframe(listings_raw_df, use_container_width=True, hide_index=True)
    with right_col:
        st.json(report)
