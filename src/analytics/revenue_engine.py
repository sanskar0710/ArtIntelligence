
import pandas as pd
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

SYNTHETIC_DIR = PROJECT_ROOT / "data" / "synthetic"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Illustrative assumption only.
# Replace this with the actual company revenue-sharing policy when available.
OWNER_SHARE_RATE = 0.70


def load_data():
    playbacks = pd.read_csv(
        SYNTHETIC_DIR / "playbacks.csv"
    )

    artworks = pd.read_csv(
        SYNTHETIC_DIR / "artworks.csv"
    )

    owners = pd.read_csv(
        SYNTHETIC_DIR / "owners.csv"
    )

    subscribers = pd.read_csv(
        SYNTHETIC_DIR / "subscribers.csv"
    )

    return playbacks, artworks, owners, subscribers


def calculate_revenue(playbacks, artworks, owners, subscribers):

    # Join playback records with artwork information
    revenue = playbacks.merge(
        artworks,
        on="artwork_id",
        how="left"
    )

    # Join artwork information with owner information
    revenue = revenue.merge(
        owners,
        on="owner_id",
        how="left"
    )
    
    # Add subscriber information for engagement analytics
    subscriber_details = subscribers[
        ["subscriber_id", "subscription_type", "age"]
    ]

    revenue = revenue.merge(
        subscriber_details,
        on="subscriber_id",
        how="left"
    )
    
    

    # Calculate revenue
    revenue["gross_revenue_units"] = (
        revenue["duration_minutes"]
        * revenue["base_rate_per_minute"]
    )

    revenue["owner_earnings_units"] = (
        revenue["gross_revenue_units"]
        * OWNER_SHARE_RATE
    )

    revenue["platform_revenue_units"] = (
        revenue["gross_revenue_units"]
        - revenue["owner_earnings_units"]
    )

    # Add month for monthly trend analysis
    revenue["playback_date"] = pd.to_datetime(
        revenue["playback_date"]
    )

    revenue["month"] = (
        revenue["playback_date"].dt.to_period("M").astype(str)
    )

    return revenue


def generate_artwork_performance(revenue):

    artwork_performance = (
        revenue.groupby(
            ["artwork_id", "owner_id", "owner_name", "category"],
            as_index=False
        )
        .agg(
            total_plays=("playback_id", "count"),
            total_duration_minutes=("duration_minutes", "sum"),
            gross_revenue_units=("gross_revenue_units", "sum"),
            owner_earnings_units=("owner_earnings_units", "sum"),
            platform_revenue_units=("platform_revenue_units", "sum")
        )
        .sort_values(
            "gross_revenue_units",
            ascending=False
        )
    )

    return artwork_performance


def generate_owner_summary(revenue):

    owner_summary = (
        revenue.groupby(
            ["owner_id", "owner_name", "owner_country"],
            as_index=False
        )
        .agg(
            total_plays=("playback_id", "count"),
            total_artworks=("artwork_id", "nunique"),
            gross_revenue_units=("gross_revenue_units", "sum"),
            owner_earnings_units=("owner_earnings_units", "sum"),
            platform_revenue_units=("platform_revenue_units", "sum")
        )
        .sort_values(
            "owner_earnings_units",
            ascending=False
        )
    )

    return owner_summary


def generate_regional_revenue(revenue):

    regional_revenue = (
        revenue.groupby(
            ["country", "state", "city"],
            as_index=False
        )
        .agg(
            total_plays=("playback_id", "count"),
            unique_subscribers=("subscriber_id", "nunique"),
            total_duration_minutes=("duration_minutes", "sum"),
            gross_revenue_units=("gross_revenue_units", "sum"),
            owner_earnings_units=("owner_earnings_units", "sum"),
            platform_revenue_units=("platform_revenue_units", "sum")
        )
        .sort_values(
            "gross_revenue_units",
            ascending=False
        )
    )

    return regional_revenue


def generate_artwork_location_performance(revenue):

    artwork_location = (
        revenue.groupby(
            ["artwork_id", "category", "country", "state", "city"],
            as_index=False
        )
        .agg(
            total_plays=("playback_id", "count"),
            total_duration_minutes=("duration_minutes", "sum"),
            gross_revenue_units=("gross_revenue_units", "sum"),
            owner_earnings_units=("owner_earnings_units", "sum"),
            platform_revenue_units=("platform_revenue_units", "sum")
        )
        .sort_values(
            "gross_revenue_units",
            ascending=False
        )
    )

    return artwork_location


def save_report(dataframe, filename):

    output_path = PROCESSED_DIR / filename

    dataframe.to_csv(
        output_path,
        index=False
    )

    print(f"Saved: {output_path}")


def main():

    print("Starting ArtIntelligence Revenue Engine...")

    playbacks, artworks, owners, subscribers = load_data()

    # Calculate playback-level revenue
    revenue = calculate_revenue(
        playbacks,
        artworks,
        owners,
        subscribers
    )

    # Generate analytical reports
    artwork_performance = generate_artwork_performance(
        revenue
    )

    owner_summary = generate_owner_summary(
        revenue
    )

    regional_revenue = generate_regional_revenue(
        revenue
    )

    artwork_location = generate_artwork_location_performance(
        revenue
    )

    # Save all reports
    save_report(
        revenue,
        "playback_revenue.csv"
    )

    save_report(
        artwork_performance,
        "artwork_performance.csv"
    )

    save_report(
        owner_summary,
        "owner_revenue_summary.csv"
    )

    save_report(
        regional_revenue,
        "regional_revenue.csv"
    )

    save_report(
        artwork_location,
        "artwork_location_performance.csv"
    )

    print("\nREVENUE ENGINE COMPLETED SUCCESSFULLY!")

    print("\nTotal Playbacks:", len(revenue))

    print(
        "Total Gross Revenue:",
        round(revenue["gross_revenue_units"].sum(), 2)
    )

    print(
        "Total Owner Earnings:",
        round(revenue["owner_earnings_units"].sum(), 2)
    )

    print(
        "Total Platform Revenue:",
        round(revenue["platform_revenue_units"].sum(), 2)
    )

    print("\nTop 5 Regions by Gross Revenue:")

    print(
        regional_revenue[
            ["country", "state", "city", "gross_revenue_units"]
        ].head(5).to_string(index=False)
    )


if __name__ == "__main__":
    main()
