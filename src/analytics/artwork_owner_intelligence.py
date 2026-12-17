
import pandas as pd
import numpy as np
from pathlib import Path


# ==================================================
# PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "hybrid"
REVENUE_DIR = PROJECT_ROOT / "reports" / "revenue"

OUTPUT_DIR = PROJECT_ROOT / "reports" / "artwork_owner_intelligence"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# LOAD DATA
# ==================================================

def load_data():

    print("\nLoading artwork owner intelligence datasets...")

    owners = pd.read_csv(DATA_DIR / "owners.csv")

    artworks = pd.read_csv(
        REVENUE_DIR / "artwork_performance.csv"
    )

    owner_revenue = pd.read_csv(
        REVENUE_DIR / "owner_revenue_summary.csv"
    )

    playbacks = pd.read_csv(
        REVENUE_DIR / "playback_revenue.csv"
    )

    playbacks["playback_timestamp"] = pd.to_datetime(
        playbacks["playback_timestamp"],
        errors="coerce"
    )

    print(f"Owners loaded: {len(owners):,}")
    print(f"Artwork records loaded: {len(artworks):,}")
    print(f"Playback records loaded: {len(playbacks):,}")

    return owners, artworks, owner_revenue, playbacks


# ==================================================
# OWNER PERFORMANCE ANALYSIS
# ==================================================

def calculate_owner_performance(owners, owner_revenue, artworks):

    print("\nAnalyzing owner performance...")

    performance = owner_revenue.copy()

    artwork_counts = artworks.groupby(
        "owner_id"
    ).agg(
        total_artworks=("artwork_id", "count"),
        high_performing_artworks=(
            "performance_status",
            lambda x: (x == "High").sum()
        ),
        underperforming_artworks=(
            "performance_status",
            lambda x: (x == "Low").sum()
        ),
        unplayed_artworks=(
            "performance_status",
            lambda x: (x == "No Playback").sum()
        )
    ).reset_index()

    performance = performance.merge(
        artwork_counts,
        on="owner_id",
        how="left",
        validate="one_to_one"
    )

    numeric_columns = [
        "total_playbacks",
        "total_duration_minutes",
        "gross_revenue",
        "owner_earnings",
        "total_artworks",
        "high_performing_artworks",
        "underperforming_artworks",
        "unplayed_artworks"
    ]

    performance[numeric_columns] = (
        performance[numeric_columns].fillna(0)
    )

    performance["owner_rank"] = (
        performance["owner_earnings"]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    performance["average_earnings_per_artwork"] = (
        performance["owner_earnings"]
        / performance["total_artworks"].replace(0, np.nan)
    ).fillna(0)

    return performance.sort_values(
        "owner_earnings",
        ascending=False
    )


# ==================================================
# ARTWORK PERFORMANCE ANALYSIS
# ==================================================

def calculate_artwork_insights(artworks):

    print("\nIdentifying top and underperforming artwork...")

    result = artworks.copy()

    result["earnings_per_playback"] = (
        result["owner_earnings"]
        / result["total_playbacks"].replace(0, np.nan)
    ).fillna(0)

    result["watch_minutes_per_playback"] = (
        result["total_duration_minutes"]
        / result["total_playbacks"].replace(0, np.nan)
    ).fillna(0)

    top_artworks = result[
        result["total_playbacks"] > 0
    ].sort_values(
        "total_playbacks",
        ascending=False
    )

    underperforming = result[
        result["performance_status"].isin(
            ["Low", "No Playback"]
        )
    ].sort_values(
        ["total_playbacks", "owner_earnings"],
        ascending=True
    )

    return result, top_artworks, underperforming


# ==================================================
# MONTHLY OWNER EARNINGS
# ==================================================

def calculate_monthly_owner_earnings(playbacks):

    print("\nAnalyzing monthly owner earnings...")

    monthly = playbacks.dropna(
        subset=["playback_timestamp"]
    ).copy()

    monthly["month"] = (
        monthly["playback_timestamp"]
        .dt.to_period("M")
        .astype(str)
    )

    result = monthly.groupby(
        ["owner_id", "month"]
    ).agg(
        total_playbacks=("playback_id", "count"),
        gross_revenue=("gross_revenue", "sum"),
        owner_earnings=("owner_earnings", "sum")
    ).reset_index()

    return result.sort_values(
        ["owner_id", "month"]
    )


# ==================================================
# OWNER REVENUE FORECAST
# ==================================================

def forecast_owner_earnings(monthly_earnings, owners):

    print("\nForecasting owner earnings...")

    if monthly_earnings.empty:
        return pd.DataFrame(columns=[
            "owner_id",
            "owner_name",
            "forecast_month",
            "historical_months",
            "forecast_owner_earnings",
            "forecast_method"
        ])

    latest_month = pd.Period(
        monthly_earnings["month"].max(),
        freq="M"
    )

    forecast_month = str(latest_month + 1)

    forecasts = []

    for owner in owners.itertuples(index=False):

        owner_data = monthly_earnings[
            monthly_earnings["owner_id"] == owner.owner_id
        ].copy()

        owner_data = owner_data.sort_values("month")

        values = owner_data["owner_earnings"].astype(float).values

        if len(values) == 0:
            forecast_value = 0.0
            method = "No historical playback data"

        elif len(values) >= 3:

            # Linear trend based on monthly owner earnings.
            x = np.arange(len(values))

            slope, intercept = np.polyfit(x, values, 1)

            forecast_value = max(
                0,
                slope * len(values) + intercept
            )

            method = "Linear trend"

        else:

            # Limited history: use the available monthly average.
            forecast_value = max(
                0,
                np.mean(values)
            )

            method = "Historical average"

        forecasts.append({

            "owner_id": owner.owner_id,
            "owner_name": owner.owner_name,
            "forecast_month": forecast_month,
            "historical_months": len(values),
            "forecast_owner_earnings": round(
                forecast_value, 2
            ),
            "forecast_method": method

        })

    return pd.DataFrame(forecasts).sort_values(
        "forecast_owner_earnings",
        ascending=False
    )


# ==================================================
# GEOGRAPHICAL PERFORMANCE
# ==================================================

def calculate_geographical_performance(playbacks):

    print("\nAnalyzing owner geographical performance...")

    result = playbacks.groupby(
        ["owner_id", "country", "state", "city"],
        dropna=False
    ).agg(
        total_playbacks=("playback_id", "count"),
        gross_revenue=("gross_revenue", "sum"),
        owner_earnings=("owner_earnings", "sum")
    ).reset_index()

    return result.sort_values(
        "owner_earnings",
        ascending=False
    )


# ==================================================
# TIME-BASED PERFORMANCE
# ==================================================

def calculate_time_performance(playbacks):

    print("\nAnalyzing playback time patterns...")

    data = playbacks.dropna(
        subset=["playback_timestamp"]
    ).copy()

    data["hour"] = data["playback_timestamp"].dt.hour

    data["day_of_week"] = (
        data["playback_timestamp"].dt.day_name()
    )

    data["date"] = (
        data["playback_timestamp"].dt.date
    )

    hourly = data.groupby(
        ["owner_id", "hour"]
    ).agg(
        total_playbacks=("playback_id", "count"),
        owner_earnings=("owner_earnings", "sum")
    ).reset_index()

    daily = data.groupby(
        ["owner_id", "day_of_week"]
    ).agg(
        total_playbacks=("playback_id", "count"),
        owner_earnings=("owner_earnings", "sum")
    ).reset_index()

    daily["day_order"] = pd.Categorical(
        daily["day_of_week"],
        categories=[
            "Monday", "Tuesday", "Wednesday",
            "Thursday", "Friday", "Saturday", "Sunday"
        ],
        ordered=True
    )

    daily = daily.sort_values(
        ["owner_id", "day_order"]
    ).drop(columns=["day_order"])

    return hourly, daily


# ==================================================
# OWNER RECOMMENDATIONS
# ==================================================

def generate_owner_recommendations(
    owner_performance,
    artwork_performance,
    monthly_earnings
):

    print("\nGenerating owner business recommendations...")

    recommendations = []

    for owner in owner_performance.itertuples(index=False):

        owner_id = owner.owner_id

        owner_artworks = artwork_performance[
            artwork_performance["owner_id"] == owner_id
        ]

        owner_months = monthly_earnings[
            monthly_earnings["owner_id"] == owner_id
        ].sort_values("month")

        high_count = owner.high_performing_artworks
        low_count = owner.underperforming_artworks
        unplayed_count = owner.unplayed_artworks

        if unplayed_count > 0:

            message = (
                f"{int(unplayed_count)} artworks have no playback "
                "history. Improve their visibility through discovery "
                "and promotional placements."
            )

            priority = "High"

        elif low_count > 0:

            message = (
                f"{int(low_count)} artworks have low playback activity. "
                "Review artwork metadata, categories and placement."
            )

            priority = "Medium"

        elif high_count > 0:

            message = (
                "Several artworks perform well. Consider promoting "
                "similar content and expanding successful collections."
            )

            priority = "Opportunity"

        else:

            message = (
                "Continue monitoring artwork engagement and improve "
                "content discoverability."
            )

            priority = "Medium"

        recommendations.append({

            "owner_id": owner_id,
            "owner_name": owner.owner_name,
            "recommendation": message,
            "priority": priority

        })

        # Identify the owner's most successful artwork.
        if not owner_artworks.empty:

            best = owner_artworks.sort_values(
                "total_playbacks",
                ascending=False
            ).iloc[0]

            recommendations.append({

                "owner_id": owner_id,
                "owner_name": owner.owner_name,
                "recommendation": (
                    f"Top artwork: {best['artwork_title']} "
                    f"with {int(best['total_playbacks'])} playbacks. "
                    "Consider promoting similar content."
                ),
                "priority": "Opportunity"

            })

        # Compare latest month with previous month where possible.
        if len(owner_months) >= 2:

            previous = owner_months.iloc[-2]["owner_earnings"]
            latest = owner_months.iloc[-1]["owner_earnings"]

            if previous > 0:

                change = (
                    (latest - previous) / previous
                ) * 100

                if change < -15:

                    recommendations.append({

                        "owner_id": owner_id,
                        "owner_name": owner.owner_name,
                        "recommendation": (
                            f"Monthly owner earnings declined by "
                            f"{abs(change):.1f}%. Review recent "
                            "content engagement and visibility."
                        ),
                        "priority": "High"

                    })

                elif change > 15:

                    recommendations.append({

                        "owner_id": owner_id,
                        "owner_name": owner.owner_name,
                        "recommendation": (
                            f"Monthly owner earnings increased by "
                            f"{change:.1f}%. Analyze the content and "
                            "timing behind this growth."
                        ),
                        "priority": "Opportunity"

                    })

    return pd.DataFrame(recommendations)


# ==================================================
# MAIN EXECUTION
# ==================================================

def main():

    print("\nARTINTELLIGENCE ARTWORK OWNER INTELLIGENCE ENGINE")
    print("=" * 60)

    owners, artworks, owner_revenue, playbacks = load_data()

    owner_performance = calculate_owner_performance(
        owners,
        owner_revenue,
        artworks
    )

    artwork_performance, top_artworks, underperforming = (
        calculate_artwork_insights(artworks)
    )

    monthly_earnings = calculate_monthly_owner_earnings(
        playbacks
    )

    forecasts = forecast_owner_earnings(
        monthly_earnings,
        owners
    )

    geographical = calculate_geographical_performance(
        playbacks
    )

    hourly, daily = calculate_time_performance(
        playbacks
    )

    recommendations = generate_owner_recommendations(
        owner_performance,
        artwork_performance,
        monthly_earnings
    )

    outputs = {

        "owner_performance.csv": owner_performance,

        "artwork_performance_details.csv": artwork_performance,

        "top_performing_artworks.csv": top_artworks,

        "underperforming_artworks.csv": underperforming,

        "monthly_owner_earnings.csv": monthly_earnings,

        "owner_earnings_forecast.csv": forecasts,

        "owner_geographical_performance.csv": geographical,

        "owner_hourly_performance.csv": hourly,

        "owner_daily_performance.csv": daily,

        "owner_business_recommendations.csv": recommendations

    }

    print("\nExporting owner intelligence reports...")

    for filename, dataframe in outputs.items():

        dataframe.to_csv(
            OUTPUT_DIR / filename,
            index=False
        )

        print(
            f"Saved: {filename} "
            f"({len(dataframe):,} records)"
        )

    print("\nARTWORK OWNER INTELLIGENCE SUMMARY")
    print("-" * 45)

    print(f"Total owners: {len(owners):,}")

    print(
        f"Total artworks: {len(artworks):,}"
    )

    print(
        f"Total owner earnings: "
        f"{artworks['owner_earnings'].sum():,.2f}"
    )

    print(
        f"High-performing artworks: "
        f"{(artworks['performance_status'] == 'High').sum():,}"
    )

    print(
        f"Underperforming artworks: "
        f"{(artworks['performance_status'] == 'Low').sum():,}"
    )

    print(
        f"Unplayed artworks: "
        f"{(artworks['performance_status'] == 'No Playback').sum():,}"
    )

    print(
        f"Owner recommendations generated: "
        f"{len(recommendations):,}"
    )

    print("\nReports saved in:")
    print(OUTPUT_DIR)

    print("\nARTWORK OWNER INTELLIGENCE COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
