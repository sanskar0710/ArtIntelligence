
import pandas as pd
import numpy as np
from pathlib import Path

# --------------------------------------------------
# PROJECT PATHS AND FINANCIAL ASSUMPTIONS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "hybrid"

OUTPUT_DIR = PROJECT_ROOT / "reports" / "revenue"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OWNER_SHARE = 0.70
PLATFORM_SHARE = 0.30


# --------------------------------------------------
# LOAD DATASETS
# --------------------------------------------------

def load_data():

    print("Loading hybrid datasets...")

    files = {
        "playbacks": "playbacks.csv",
        "artworks": "artworks.csv",
        "owners": "owners.csv",
        "subscribers": "subscribers.csv",
        "subscriptions": "subscriptions.csv"
    }

    data = {}

    for name, filename in files.items():

        filepath = DATA_DIR / filename

        if not filepath.exists():
            raise FileNotFoundError(filepath)

        data[name] = pd.read_csv(filepath)

    return data


# --------------------------------------------------
# 1. CALCULATE PLAYBACK REVENUE
# --------------------------------------------------

def calculate_playback_revenue(playbacks, artworks):

    print("Calculating artwork playback revenue...")

    artwork_columns = [
        "artwork_id",
        "artwork_title",
        "artist_name",
        "owner_id",
        "platform_category",
        "base_rate_per_minute"
    ]

    merged = playbacks.merge(
        artworks[artwork_columns],
        on="artwork_id",
        how="left",
        validate="many_to_one"
    )

    merged["playback_timestamp"] = pd.to_datetime(
        merged["playback_timestamp"],
        errors="raise"
    )

    # Revenue = playback duration x rate per minute.
    merged["gross_playback_revenue"] = (
        merged["duration_minutes"]
        * merged["base_rate_per_minute"]
    )

    merged["owner_earnings"] = (
        merged["gross_playback_revenue"]
        * OWNER_SHARE
    )

    merged["platform_playback_revenue"] = (
        merged["gross_playback_revenue"]
        * PLATFORM_SHARE
    )

    merged["month"] = (
        merged["playback_timestamp"]
        .dt.to_period("M")
        .astype(str)
    )

    merged["date"] = (
        merged["playback_timestamp"].dt.date
    )

    return merged


# --------------------------------------------------
# 2. ARTWORK PERFORMANCE
# --------------------------------------------------

def calculate_artwork_performance(playback_revenue, artworks):

    print("Calculating artwork performance...")

    performance = (
        playback_revenue.groupby(
            [
                "artwork_id",
                "artwork_title",
                "artist_name",
                "owner_id",
                "platform_category"
            ],
            as_index=False
        )
        .agg(
            total_playbacks=("playback_id", "count"),
            total_duration_minutes=("duration_minutes", "sum"),
            gross_revenue=("gross_playback_revenue", "sum"),
            owner_earnings=("owner_earnings", "sum"),
            platform_revenue=("platform_playback_revenue", "sum")
        )
    )

    performance = artworks[
        [
            "artwork_id",
            "artwork_title",
            "artist_name",
            "owner_id",
            "platform_category",
            "engagement_trend",
            "quality_score"
        ]
    ].merge(
        performance,
        on=[
            "artwork_id",
            "artwork_title",
            "artist_name",
            "owner_id",
            "platform_category"
        ],
        how="left",
        validate="one_to_one"
    )

    performance["total_playbacks"] = (
        performance["total_playbacks"].fillna(0).astype(int)
    )

    numeric_columns = [
        "total_duration_minutes",
        "gross_revenue",
        "owner_earnings",
        "platform_revenue"
    ]

    performance[numeric_columns] = (
        performance[numeric_columns].fillna(0)
    )

    performance["performance_rank"] = (
        performance["gross_revenue"]
        .rank(method="dense", ascending=False)
        .astype(int)
    )

    performance["performance_status"] = np.select(
        [
            performance["total_playbacks"] == 0,
            performance["gross_revenue"] >= performance[
                "gross_revenue"
            ].quantile(0.75)
        ],
        [
            "No Playback",
            "High Performing"
        ],
        default="Standard Performing"
    )

    return performance.sort_values(
        "gross_revenue",
        ascending=False
    )


# --------------------------------------------------
# 3. OWNER EARNINGS
# --------------------------------------------------

def calculate_owner_earnings(
    owners,
    artwork_performance
):

    print("Calculating owner earnings...")

    summary = (
        artwork_performance.groupby(
            "owner_id",
            as_index=False
        )
        .agg(
            total_artworks=("artwork_id", "count"),
            total_playbacks=("total_playbacks", "sum"),
            gross_revenue=("gross_revenue", "sum"),
            owner_earnings=("owner_earnings", "sum"),
            platform_revenue=("platform_revenue", "sum")
        )
    )

    summary = owners.merge(
        summary,
        on="owner_id",
        how="left",
        validate="one_to_one"
    )

    numeric_columns = [
        "total_artworks",
        "total_playbacks",
        "gross_revenue",
        "owner_earnings",
        "platform_revenue"
    ]

    summary[numeric_columns] = (
        summary[numeric_columns].fillna(0)
    )

    summary["total_artworks"] = (
        summary["total_artworks"].astype(int)
    )

    summary["total_playbacks"] = (
        summary["total_playbacks"].astype(int)
    )

    return summary.sort_values(
        "owner_earnings",
        ascending=False
    )


# --------------------------------------------------
# 4. MONTHLY PLAYBACK REVENUE
# --------------------------------------------------

def calculate_monthly_revenue(playback_revenue):

    print("Calculating monthly revenue...")

    monthly = (
        playback_revenue.groupby(
            "month",
            as_index=False
        )
        .agg(
            total_playbacks=("playback_id", "count"),
            gross_revenue=("gross_playback_revenue", "sum"),
            owner_earnings=("owner_earnings", "sum"),
            platform_revenue=("platform_playback_revenue", "sum")
        )
    )

    return monthly.sort_values("month")


# --------------------------------------------------
# 5. REGIONAL REVENUE
# --------------------------------------------------

def calculate_regional_revenue(playback_revenue):

    print("Calculating regional revenue...")

    regional = (
        playback_revenue.groupby(
            ["country", "state", "city"],
            as_index=False
        )
        .agg(
            total_playbacks=("playback_id", "count"),
            gross_revenue=("gross_playback_revenue", "sum"),
            owner_earnings=("owner_earnings", "sum"),
            platform_revenue=("platform_playback_revenue", "sum")
        )
    )

    return regional.sort_values(
        "gross_revenue",
        ascending=False
    )


# --------------------------------------------------
# 6. CATEGORY REVENUE
# --------------------------------------------------

def calculate_category_revenue(playback_revenue):

    print("Calculating category revenue...")

    category = (
        playback_revenue.groupby(
            "platform_category",
            as_index=False
        )
        .agg(
            total_playbacks=("playback_id", "count"),
            total_duration_minutes=("duration_minutes", "sum"),
            gross_revenue=("gross_playback_revenue", "sum"),
            owner_earnings=("owner_earnings", "sum"),
            platform_revenue=("platform_playback_revenue", "sum")
        )
    )

    return category.sort_values(
        "gross_revenue",
        ascending=False
    )


# --------------------------------------------------
# 7. SUBSCRIPTION REVENUE
# --------------------------------------------------

def calculate_subscription_revenue(subscriptions):

    print("Calculating subscription revenue...")

    summary = (
        subscriptions.groupby(
            ["subscription_type", "subscription_status"],
            as_index=False
        )
        .agg(
            subscriber_count=("subscription_id", "count"),
            monthly_fees=("monthly_fee", "sum")
        )
    )

    active = subscriptions[
        subscriptions["subscription_status"] == "Active"
    ]

    mrr = active["monthly_fee"].sum()

    active_subscribers = active["subscriber_id"].nunique()

    return summary, mrr, active_subscribers


# --------------------------------------------------
# 8. SAVE OUTPUTS
# --------------------------------------------------

def save_report(dataframe, filename):

    filepath = OUTPUT_DIR / filename

    dataframe.to_csv(
        filepath,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Saved: {filepath.name}")


# --------------------------------------------------
# 9. MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\nARTINTELLIGENCE REVENUE ENGINE")
    print("=" * 55)

    data = load_data()

    playback_revenue = calculate_playback_revenue(
        data["playbacks"],
        data["artworks"]
    )

    artwork_performance = calculate_artwork_performance(
        playback_revenue,
        data["artworks"]
    )

    owner_earnings = calculate_owner_earnings(
        data["owners"],
        artwork_performance
    )

    monthly_revenue = calculate_monthly_revenue(
        playback_revenue
    )

    regional_revenue = calculate_regional_revenue(
        playback_revenue
    )

    category_revenue = calculate_category_revenue(
        playback_revenue
    )

    subscription_summary, mrr, active_subscribers = (
        calculate_subscription_revenue(
            data["subscriptions"]
        )
    )

    # Save analytical datasets.
    save_report(
        playback_revenue,
        "playback_revenue.csv"
    )

    save_report(
        artwork_performance,
        "artwork_performance.csv"
    )

    save_report(
        owner_earnings,
        "owner_revenue_summary.csv"
    )

    save_report(
        monthly_revenue,
        "monthly_playback_revenue.csv"
    )

    save_report(
        regional_revenue,
        "regional_revenue.csv"
    )

    save_report(
        category_revenue,
        "category_revenue.csv"
    )

    save_report(
        subscription_summary,
        "subscription_revenue_summary.csv"
    )

    # --------------------------------------------------
    # FINANCIAL SUMMARY
    # --------------------------------------------------

    gross_revenue = (
        playback_revenue["gross_playback_revenue"].sum()
    )

    total_owner_earnings = (
        playback_revenue["owner_earnings"].sum()
    )

    platform_playback_revenue = (
        playback_revenue["platform_playback_revenue"].sum()
    )

    print("\n" + "=" * 55)
    print("REVENUE ENGINE SUMMARY")
    print("=" * 55)

    print(f"Total playbacks: {len(playback_revenue):,}")

    print(f"Gross playback revenue: {gross_revenue:,.2f}")

    print(f"Artwork owner earnings: {total_owner_earnings:,.2f}")

    print(f"Platform playback revenue: {platform_playback_revenue:,.2f}")

    print(f"Active subscribers: {active_subscribers:,}")

    print(f"Subscription MRR: {mrr:,.2f}")

    print("\nRevenue assumptions:")
    print(f"Owner share: {OWNER_SHARE * 100:.0f}%")
    print(f"Platform share: {PLATFORM_SHARE * 100:.0f}%")

    print("\nAll revenue reports generated successfully.")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
