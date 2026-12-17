
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def load_data():
    return pd.read_csv(
        PROCESSED_DIR / "playback_revenue.csv",
        parse_dates=["playback_date"]
    )


def save_report(dataframe, filename):
    output_path = REPORTS_DIR / filename
    dataframe.to_csv(output_path, index=False)
    print(f"Saved: {output_path}")


def generate_category_performance(data):
    return (
        data.groupby("category", as_index=False)
        .agg(
            total_plays=("playback_id", "count"),
            total_duration_minutes=("duration_minutes", "sum"),
            gross_revenue_units=("gross_revenue_units", "sum"),
            owner_earnings_units=("owner_earnings_units", "sum"),
            platform_revenue_units=("platform_revenue_units", "sum")
        )
        .sort_values("gross_revenue_units", ascending=False)
    )


def generate_monthly_revenue(data):
    data = data.copy()
    data["month"] = data["playback_date"].dt.to_period("M").astype(str)

    return (
        data.groupby("month", as_index=False)
        .agg(
            total_plays=("playback_id", "count"),
            gross_revenue_units=("gross_revenue_units", "sum"),
            owner_earnings_units=("owner_earnings_units", "sum"),
            platform_revenue_units=("platform_revenue_units", "sum")
        )
        .sort_values("month")
    )


def generate_engagement_analysis(data):
    return (
        data.groupby(
            ["category", "subscription_type"],
            as_index=False
        )
        .agg(
            total_plays=("playback_id", "count"),
            average_play_duration=("duration_minutes", "mean"),
            total_duration_minutes=("duration_minutes", "sum"),
            revenue_per_play=("gross_revenue_units", "mean")
        )
        .round(2)
    )


def generate_regional_analysis(data):
    return (
        data.groupby(
            ["country", "state", "city"],
            as_index=False
        )
        .agg(
            total_plays=("playback_id", "count"),
            unique_subscribers=("subscriber_id", "nunique"),
            average_play_duration=("duration_minutes", "mean"),
            gross_revenue_units=("gross_revenue_units", "sum"),
            owner_earnings_units=("owner_earnings_units", "sum"),
            platform_revenue_units=("platform_revenue_units", "sum")
        )
        .sort_values("gross_revenue_units", ascending=False)
        .round(2)
    )


def generate_executive_summary(data):
    summary = {
        "total_plays": len(data),
        "unique_subscribers": data["subscriber_id"].nunique(),
        "unique_artworks": data["artwork_id"].nunique(),
        "unique_owners": data["owner_id"].nunique(),
        "gross_revenue_units": data["gross_revenue_units"].sum(),
        "owner_earnings_units": data["owner_earnings_units"].sum(),
        "platform_revenue_units": data["platform_revenue_units"].sum(),
        "average_play_duration_minutes": data["duration_minutes"].mean(),
        "average_revenue_per_play": data["gross_revenue_units"].mean(),
        "countries_represented": data["country"].nunique(),
        "cities_represented": data["city"].nunique()
    }

    return pd.DataFrame(
        list(summary.items()),
        columns=["metric", "value"]
    )


def main():
    print("Starting Business Analytics...")

    data = load_data()

    reports = {
        "category_performance.csv": generate_category_performance(data),
        "monthly_revenue.csv": generate_monthly_revenue(data),
        "engagement_analysis.csv": generate_engagement_analysis(data),
        "regional_analysis.csv": generate_regional_analysis(data),
        "executive_summary.csv": generate_executive_summary(data)
    }

    for filename, report in reports.items():
        save_report(report, filename)

    print("\nBUSINESS ANALYTICS COMPLETED SUCCESSFULLY!")

    print("\nTop 5 Categories:")
    print(
        reports["category_performance.csv"]
        .head(5)
        .to_string(index=False)
    )

    print("\nTop 5 Regions:")
    print(
        reports["regional_analysis.csv"][
            ["country", "state", "city", "gross_revenue_units"]
        ].head(5).to_string(index=False)
    )


if __name__ == "__main__":
    main()
