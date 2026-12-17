
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "hybrid"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "revenue"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OWNER_SHARE = 0.70
PLATFORM_SHARE = 0.30


# --------------------------------------------------
# LOAD DATA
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

    for key, filename in files.items():
        path = DATA_DIR / filename

        if not path.exists():
            raise FileNotFoundError(f"Missing dataset: {path}")

        data[key] = pd.read_csv(path)

    print("All datasets loaded successfully.")

    return data


# --------------------------------------------------
# PLAYBACK REVENUE CALCULATION
# --------------------------------------------------

def calculate_playback_revenue(data):
    print("\nCalculating playback revenue...")

    playbacks = data["playbacks"].copy()
    artworks = data["artworks"].copy()

    required_playback = {
        "playback_id", "artwork_id", "duration_minutes",
        "subscriber_id", "device_id", "playback_timestamp"
    }

    required_artwork = {
        "artwork_id", "owner_id", "base_rate_per_minute"
    }

    if not required_playback.issubset(playbacks.columns):
        raise ValueError(
            f"Missing playback columns: "
            f"{required_playback - set(playbacks.columns)}"
        )

    if not required_artwork.issubset(artworks.columns):
        raise ValueError(
            f"Missing artwork columns: "
            f"{required_artwork - set(artworks.columns)}"
        )

    playbacks["playback_timestamp"] = pd.to_datetime(
        playbacks["playback_timestamp"], errors="coerce"
    )

    playbacks = playbacks.dropna(
        subset=["playback_timestamp", "duration_minutes"]
    )

    playbacks = playbacks.merge(
        artworks[
            ["artwork_id", "owner_id", "base_rate_per_minute"]
        ],
        on="artwork_id",
        how="left",
        validate="many_to_one"
    )

    if playbacks["owner_id"].isna().any():
        raise ValueError("Some playbacks have no matching artwork owner.")

    playbacks["gross_revenue"] = (
        playbacks["duration_minutes"]
        * playbacks["base_rate_per_minute"]
    )

    playbacks["owner_earnings"] = (
        playbacks["gross_revenue"] * OWNER_SHARE
    )

    playbacks["platform_revenue"] = (
        playbacks["gross_revenue"] * PLATFORM_SHARE
    )

    playbacks["date"] = (
        playbacks["playback_timestamp"].dt.date
    )

    playbacks["month"] = (
        playbacks["playback_timestamp"].dt.to_period("M").astype(str)
    )

    playbacks["hour"] = (
        playbacks["playback_timestamp"].dt.hour
    )

    return playbacks


# --------------------------------------------------
# ARTWORK PERFORMANCE
# --------------------------------------------------

def calculate_artwork_performance(playbacks, artworks):

    print("Analyzing artwork performance...")

    performance = playbacks.groupby(
        "artwork_id"
    ).agg(
        total_playbacks=("playback_id", "count"),
        total_duration_minutes=("duration_minutes", "sum"),
        gross_revenue=("gross_revenue", "sum"),
        owner_earnings=("owner_earnings", "sum"),
        platform_revenue=("platform_revenue", "sum")
    ).reset_index()

    performance = artworks.merge(
        performance,
        on="artwork_id",
        how="left"
    )

    numeric_columns = [
        "total_playbacks",
        "total_duration_minutes",
        "gross_revenue",
        "owner_earnings",
        "platform_revenue"
    ]

    performance[numeric_columns] = (
        performance[numeric_columns].fillna(0)
    )

    performance["performance_rank"] = (
        performance["total_playbacks"]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    performance["performance_status"] = "Moderate"

    played = performance["total_playbacks"] > 0

    if played.any():
        performance.loc[
            played & (
                performance["total_playbacks"]
                >= performance.loc[played, "total_playbacks"].quantile(0.75)
            ),
            "performance_status"
        ] = "High"

        performance.loc[
            played & (
                performance["total_playbacks"]
                <= performance.loc[played, "total_playbacks"].quantile(0.25)
            ),
            "performance_status"
        ] = "Low"

    performance.loc[~played, "performance_status"] = "No Playback"

    return performance.sort_values(
        "total_playbacks", ascending=False
    )


# --------------------------------------------------
# OWNER REVENUE
# --------------------------------------------------

def calculate_owner_revenue(playbacks, owners):

    print("Calculating artwork owner earnings...")

    summary = playbacks.groupby(
        "owner_id"
    ).agg(
        total_playbacks=("playback_id", "count"),
        total_duration_minutes=("duration_minutes", "sum"),
        gross_revenue=("gross_revenue", "sum"),
        owner_earnings=("owner_earnings", "sum")
    ).reset_index()

    summary = owners.merge(
        summary,
        on="owner_id",
        how="left"
    )

    columns = [
        "total_playbacks",
        "total_duration_minutes",
        "gross_revenue",
        "owner_earnings"
    ]

    summary[columns] = summary[columns].fillna(0)

    return summary.sort_values(
        "owner_earnings", ascending=False
    )


# --------------------------------------------------
# MONTHLY REVENUE
# --------------------------------------------------

def calculate_monthly_revenue(playbacks):

    return playbacks.groupby(
        "month"
    ).agg(
        total_playbacks=("playback_id", "count"),
        gross_revenue=("gross_revenue", "sum"),
        owner_earnings=("owner_earnings", "sum"),
        platform_revenue=("platform_revenue", "sum")
    ).reset_index().sort_values("month")


# --------------------------------------------------
# REGIONAL REVENUE
# --------------------------------------------------


def calculate_regional_revenue(playbacks, subscribers):

    print("Analyzing regional revenue...")

    # Keep only the required subscriber location columns.
    location_data = subscribers[
        ["subscriber_id", "country", "state", "city"]
    ].copy()

    # Remove any existing location columns before merging.
    regional = playbacks.drop(
        columns=["country", "state", "city"],
        errors="ignore"
    ).merge(
        location_data,
        on="subscriber_id",
        how="left",
        validate="many_to_one"
    )

    # Check for missing location information.
    if regional[["country", "state", "city"]].isna().any().any():
        print("Warning: Some playback records have missing location data.")

    # Calculate regional revenue.
    result = regional.groupby(
        ["country", "state", "city"],
        dropna=False
    ).agg(
        total_playbacks=("playback_id", "count"),
        gross_revenue=("gross_revenue", "sum"),
        platform_revenue=("platform_revenue", "sum")
    ).reset_index()

    return result.sort_values(
        "gross_revenue",
        ascending=False
    )



# --------------------------------------------------
# CATEGORY REVENUE
# --------------------------------------------------

def calculate_category_revenue(playbacks, artworks):

    category_data = playbacks.merge(
        artworks[["artwork_id", "platform_category"]],
        on="artwork_id",
        how="left",
        validate="many_to_one"
    )

    return category_data.groupby(
        "platform_category"
    ).agg(
        total_playbacks=("playback_id", "count"),
        gross_revenue=("gross_revenue", "sum"),
        owner_earnings=("owner_earnings", "sum"),
        platform_revenue=("platform_revenue", "sum")
    ).reset_index().sort_values(
        "gross_revenue", ascending=False
    )


# --------------------------------------------------
# SUBSCRIPTION REVENUE
# --------------------------------------------------

def calculate_subscription_revenue(subscriptions):

    print("Analyzing subscription revenue...")

    summary = subscriptions.groupby(
        ["subscription_type", "subscription_status"]
    ).agg(
        subscription_count=("subscription_id", "count"),
        subscriber_count=("subscriber_id", "nunique"),
        subscription_fees=("monthly_fee", "sum")
    ).reset_index()

    active = subscriptions[
        subscriptions["subscription_status"] == "Active"
    ]

    active_mrr = active["monthly_fee"].sum()

    active_subscribers = active["subscriber_id"].nunique()

    return summary, active_mrr, active_subscribers


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\nARTINTELLIGENCE HYBRID REVENUE ENGINE")
    print("=" * 50)

    data = load_data()

    playback_revenue = calculate_playback_revenue(data)

    artwork_performance = calculate_artwork_performance(
        playback_revenue,
        data["artworks"]
    )

    owner_revenue = calculate_owner_revenue(
        playback_revenue,
        data["owners"]
    )

    monthly_revenue = calculate_monthly_revenue(
        playback_revenue
    )

    regional_revenue = calculate_regional_revenue(
        playback_revenue,
        data["subscribers"]
    )

    category_revenue = calculate_category_revenue(
        playback_revenue,
        data["artworks"]
    )

    subscription_summary, active_mrr, active_subscribers = (
        calculate_subscription_revenue(data["subscriptions"])
    )

    outputs = {
        "playback_revenue.csv": playback_revenue,
        "artwork_performance.csv": artwork_performance,
        "owner_revenue_summary.csv": owner_revenue,
        "monthly_playback_revenue.csv": monthly_revenue,
        "regional_revenue.csv": regional_revenue,
        "category_revenue.csv": category_revenue,
        "subscription_revenue_summary.csv": subscription_summary
    }

    print("\nExporting analytical reports...")

    for filename, dataframe in outputs.items():

        dataframe.to_csv(
            OUTPUT_DIR / filename,
            index=False
        )

        print(f"Saved: {filename}")

    gross = playback_revenue["gross_revenue"].sum()
    owner_total = playback_revenue["owner_earnings"].sum()
    platform_total = playback_revenue["platform_revenue"].sum()

    print("\nREVENUE SUMMARY")
    print("-" * 40)

    print(f"Gross Playback Revenue: {gross:,.2f}")
    print(f"Artwork Owner Earnings: {owner_total:,.2f}")
    print(f"Platform Playback Revenue: {platform_total:,.2f}")
    print(f"Active Subscribers: {active_subscribers:,}")
    print(f"Subscription MRR: {active_mrr:,.2f}")

    print("\nAll reports saved in:")
    print(OUTPUT_DIR)

    print("\nREVENUE ENGINE COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
