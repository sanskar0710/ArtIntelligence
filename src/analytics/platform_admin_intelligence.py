
import pandas as pd
import numpy as np
from pathlib import Path

from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import MinMaxScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "hybrid"
REVENUE_DIR = PROJECT_ROOT / "reports" / "revenue"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "platform_admin_intelligence"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_data():
    print("\nLoading platform administration datasets...")

    subscribers = pd.read_csv(DATA_DIR / "subscribers.csv")
    subscriptions = pd.read_csv(DATA_DIR / "subscriptions.csv")
    devices = pd.read_csv(DATA_DIR / "devices.csv")
    playbacks = pd.read_csv(DATA_DIR / "playbacks.csv")
    artworks = pd.read_csv(DATA_DIR / "artworks.csv")

    playback_revenue = pd.read_csv(REVENUE_DIR / "playback_revenue.csv")
    monthly_revenue = pd.read_csv(REVENUE_DIR / "monthly_playback_revenue.csv")

    playbacks["playback_timestamp"] = pd.to_datetime(
        playbacks["playback_timestamp"], errors="coerce"
    )

    playback_revenue["playback_timestamp"] = pd.to_datetime(
        playback_revenue["playback_timestamp"], errors="coerce"
    )

    print(f"Subscribers loaded: {len(subscribers):,}")
    print(f"Subscriptions loaded: {len(subscriptions):,}")
    print(f"Devices loaded: {len(devices):,}")
    print(f"Playbacks loaded: {len(playbacks):,}")
    print(f"Artwork records loaded: {len(artworks):,}")

    return (
        subscribers,
        subscriptions,
        devices,
        playbacks,
        artworks,
        playback_revenue,
        monthly_revenue
    )


def analyze_subscriber_activity(subscribers, playbacks):
    print("\nAnalyzing subscriber activity...")

    activity = playbacks.groupby("subscriber_id").agg(
        total_playbacks=("playback_id", "count"),
        total_watch_minutes=("duration_minutes", "sum"),
        average_watch_minutes=("duration_minutes", "mean"),
        last_playback=("playback_timestamp", "max"),
        unique_artworks=("artwork_id", "nunique")
    ).reset_index()

    result = subscribers.merge(activity, on="subscriber_id", how="left")

    result["total_playbacks"] = result["total_playbacks"].fillna(0)
    result["total_watch_minutes"] = result["total_watch_minutes"].fillna(0)
    result["average_watch_minutes"] = result["average_watch_minutes"].fillna(0)
    result["unique_artworks"] = result["unique_artworks"].fillna(0)

    result["engagement_segment"] = np.select(
        [
            result["total_playbacks"] >= 40,
            result["total_playbacks"] >= 15,
            result["total_playbacks"] >= 1
        ],
        [
            "Highly Active",
            "Moderately Active",
            "Low Activity"
        ],
        default="Inactive"
    )

    result["last_playback"] = pd.to_datetime(
        result["last_playback"], errors="coerce"
    )

    return result


def analyze_subscriptions(subscriptions, subscribers):
    print("\nAnalyzing subscription performance...")

    subscription_summary = subscriptions.groupby(
        ["subscription_type", "subscription_status"]
    ).agg(
        subscriber_count=("subscriber_id", "nunique"),
        monthly_revenue=("monthly_fee", "sum")
    ).reset_index()

    status_summary = subscriptions.groupby("subscription_status").agg(
        subscriber_count=("subscriber_id", "nunique"),
        subscription_revenue=("monthly_fee", "sum")
    ).reset_index()

    active = subscriptions[
        subscriptions["subscription_status"] == "Active"
    ]

    mrr = active["monthly_fee"].sum()

    total_subscribers = subscribers["subscriber_id"].nunique()
    active_subscribers = active["subscriber_id"].nunique()

    metrics = pd.DataFrame([{
        "total_subscribers": total_subscribers,
        "active_subscribers": active_subscribers,
        "inactive_or_cancelled_subscribers": total_subscribers - active_subscribers,
        "active_subscription_mrr": mrr,
        "active_subscription_arr_estimate": mrr * 12,
        "active_subscription_rate_percent":
            (active_subscribers / total_subscribers * 100)
            if total_subscribers else 0
    }])

    return subscription_summary, status_summary, metrics


def calculate_churn_risk(activity, subscriptions):
    print("\nIdentifying potential churn-risk subscribers...")

    result = activity.copy()

    result["signup_date"] = pd.to_datetime(
        result["signup_date"], errors="coerce"
    )

    result = result.merge(
        subscriptions[["subscriber_id", "subscription_status", "subscription_type"]],
        on="subscriber_id",
        how="left"
    )

    result["churn_risk_score"] = np.select(
        [
            result["subscription_status"] != "Active",
            result["total_playbacks"] == 0,
            result["total_playbacks"] < 5,
            result["total_playbacks"] < 15
        ],
        [100, 90, 75, 45],
        default=15
    )

    result["churn_risk_level"] = np.select(
        [
            result["churn_risk_score"] >= 75,
            result["churn_risk_score"] >= 40
        ],
        ["High", "Medium"],
        default="Low"
    )

    result["risk_reason"] = np.select(
        [
            result["subscription_status"] != "Active",
            result["total_playbacks"] == 0,
            result["total_playbacks"] < 5,
            result["total_playbacks"] < 15
        ],
        [
            "Subscription is not active",
            "No recorded playback activity",
            "Very limited playback activity",
            "Below-average playback activity"
        ],
        default="Healthy engagement"
    )

    return result



def identify_upgrade_opportunities(subscribers, subscriptions):
    print("\nIdentifying subscription upgrade opportunities...")

    # Use subscription records as the source of truth
    subscription_details = subscriptions[
        ["subscriber_id", "subscription_type", "subscription_status"]
    ].drop_duplicates(subset=["subscriber_id"])

    result = subscribers.drop(
        columns=["subscription_type", "subscription_status"],
        errors="ignore"
    ).merge(
        subscription_details,
        on="subscriber_id",
        how="left"
    )

    result["upgrade_opportunity"] = np.select(
        [
            (result["subscription_status"] == "Active")
            & (result["subscription_type"] == "Basic"),

            (result["subscription_status"] == "Active")
            & (result["subscription_type"] == "Premium")
        ],
        [
            "Potential Premium Upgrade",
            "Potential Family Upgrade"
        ],
        default="No Immediate Upgrade Opportunity"
    )

    result["upgrade_priority"] = np.where(
        result["upgrade_opportunity"] != "No Immediate Upgrade Opportunity",
        "Review",
        "Not Applicable"
    )

    return result



def analyze_device_usage(devices, playbacks):
    print("\nAnalyzing device usage...")

    device_activity = playbacks.groupby("device_id").agg(
        total_playbacks=("playback_id", "count"),
        total_watch_minutes=("duration_minutes", "sum"),
        unique_subscribers=("subscriber_id", "nunique")
    ).reset_index()

    result = devices.merge(
        device_activity,
        on="device_id",
        how="left"
    )

    result["total_playbacks"] = result["total_playbacks"].fillna(0)
    result["total_watch_minutes"] = result["total_watch_minutes"].fillna(0)
    result["unique_subscribers"] = result["unique_subscribers"].fillna(0)

    result["device_activity_status"] = np.where(
        result["total_playbacks"] > 0,
        "Active",
        "Unused"
    )

    return result


def detect_playback_anomalies(playbacks):
    print("\nDetecting playback anomalies...")

    result = playbacks.copy()

    duration_mean = result["duration_minutes"].mean()
    duration_std = result["duration_minutes"].std()

    result["duration_z_score"] = (
        (result["duration_minutes"] - duration_mean) / duration_std
        if duration_std and not np.isnan(duration_std)
        else 0
    )

    subscriber_counts = result.groupby(
        "subscriber_id"
    )["playback_id"].transform("count")

    device_counts = result.groupby(
        "device_id"
    )["playback_id"].transform("count")

    result["anomaly_reason"] = np.select(
        [
            result["duration_minutes"] <= 0,
            result["duration_z_score"].abs() > 3,
            subscriber_counts > 100,
            device_counts > 100
        ],
        [
            "Invalid playback duration",
            "Unusually long or short playback",
            "Unusually high subscriber playback volume",
            "Unusually high device playback volume"
        ],
        default=""
    )

    anomalies = result[result["anomaly_reason"] != ""].copy()

    anomalies["anomaly_severity"] = np.where(
        anomalies["duration_z_score"].abs() > 3,
        "High",
        "Review"
    )

    return anomalies


def forecast_platform_revenue(monthly_revenue):
    print("\nForecasting platform playback revenue...")

    monthly = monthly_revenue.copy()

    monthly["month"] = pd.to_datetime(
        monthly["month"], errors="coerce"
    )

    monthly = monthly.dropna(subset=["month"]).sort_values("month")

    revenue_column = (
        "platform_revenue"
        if "platform_revenue" in monthly.columns
        else "gross_revenue"
    )

    monthly = monthly.groupby("month", as_index=False)[
        revenue_column
    ].sum()

    monthly = monthly.rename(
        columns={revenue_column: "historical_platform_revenue"}
    )

    monthly["month_number"] = np.arange(len(monthly))

    if len(monthly) >= 3:
        model = LinearRegression()
        model.fit(
            monthly[["month_number"]],
            monthly["historical_platform_revenue"]
        )

        future_numbers = np.arange(
            len(monthly), len(monthly) + 3
        )

        predictions = model.predict(
            pd.DataFrame({"month_number": future_numbers})
        )

        method = "Linear trend projection"
    else:
        average = monthly["historical_platform_revenue"].mean()
        predictions = np.repeat(average, 3)
        future_numbers = np.arange(len(monthly), len(monthly) + 3)
        method = "Historical average projection"

    last_month = (
        monthly["month"].max()
        if not monthly.empty
        else pd.Timestamp.today().to_period("M").to_timestamp()
    )

    future_dates = [
        last_month + pd.DateOffset(months=int(i + 1))
        for i in range(3)
    ]

    forecast = pd.DataFrame({
        "forecast_month": future_dates,
        "forecast_platform_revenue": np.maximum(predictions, 0),
        "forecast_method": method
    })

    return monthly.drop(columns=["month_number"]), forecast



def generate_admin_recommendations(
    activity,
    subscriptions,
    devices,
    anomalies,
    forecast,
    upgrade_analysis
):
    print("\nGenerating platform business recommendations...")

    recommendations = []

    high_risk = (activity["churn_risk_level"] == "High").sum()
    inactive = (activity["engagement_segment"] == "Inactive").sum()

    upgrade_candidates = (
        upgrade_analysis["upgrade_opportunity"]
        != "No Immediate Upgrade Opportunity"
    ).sum()

    unused_devices = (
        devices["device_activity_status"] == "Unused"
    ).sum()

    if high_risk:
        recommendations.append({
            "area": "Subscriber Retention",
            "finding": f"{high_risk} subscribers have high churn-risk scores.",
            "recommendation": "Review inactive and low-engagement subscribers and test personalized re-engagement campaigns.",
            "priority": "High"
        })

    if inactive:
        recommendations.append({
            "area": "Subscriber Engagement",
            "finding": f"{inactive} subscribers have no recorded playback activity.",
            "recommendation": "Introduce onboarding messages, content discovery suggestions, and engagement campaigns.",
            "priority": "High"
        })

    if upgrade_candidates:
        recommendations.append({
            "area": "Subscription Growth",
            "finding": f"{upgrade_candidates} active subscribers are potential upgrade candidates.",
            "recommendation": "Test relevant premium and family-plan offers based on subscriber engagement.",
            "priority": "Medium"
        })

    if unused_devices:
        recommendations.append({
            "area": "Device Utilization",
            "finding": f"{unused_devices} registered devices have no playback records.",
            "recommendation": "Review device deployment, connectivity, and installation status.",
            "priority": "Medium"
        })

    if len(anomalies):
        recommendations.append({
            "area": "Playback Monitoring",
            "finding": f"{len(anomalies)} playback records were flagged for review.",
            "recommendation": "Investigate flagged records before treating them as fraud or technical failures.",
            "priority": "High"
        })

    if not forecast.empty:
        recommendations.append({
            "area": "Revenue Planning",
            "finding": "A three-month platform playback revenue projection is available.",
            "recommendation": "Use the projection as a planning baseline and compare it with actual monthly revenue.",
            "priority": "Medium"
        })

    return pd.DataFrame(recommendations)



def save_report(data, filename):
    path = OUTPUT_DIR / filename
    data.to_csv(path, index=False)
    print(f"Saved: {filename} ({len(data):,} records)")


def main():
    print("\nARTINTELLIGENCE PLATFORM ADMIN INTELLIGENCE ENGINE")
    print("=" * 65)

    (
        subscribers,
        subscriptions,
        devices,
        playbacks,
        artworks,
        playback_revenue,
        monthly_revenue
    ) = load_data()

    activity = analyze_subscriber_activity(subscribers, playbacks)

    subscription_summary, status_summary, subscription_metrics = (
        analyze_subscriptions(subscriptions, subscribers)
    )

    churn_analysis = calculate_churn_risk(activity, subscriptions)

    upgrade_analysis = identify_upgrade_opportunities(
        subscribers, subscriptions
    )

    device_analysis = analyze_device_usage(devices, playbacks)

    anomalies = detect_playback_anomalies(playbacks)

    historical_revenue, revenue_forecast = forecast_platform_revenue(
        monthly_revenue
    )

    recommendations = generate_admin_recommendations(
    churn_analysis,
    subscriptions,
    device_analysis,
    anomalies,
    revenue_forecast,
    upgrade_analysis
)

    print("\nExporting platform administration reports...")

    save_report(activity, "subscriber_activity_segments.csv")
    save_report(subscription_summary, "subscription_performance.csv")
    save_report(status_summary, "subscription_status_summary.csv")
    save_report(subscription_metrics, "platform_subscription_metrics.csv")
    save_report(churn_analysis, "subscriber_churn_risk.csv")
    save_report(upgrade_analysis, "subscription_upgrade_opportunities.csv")
    save_report(device_analysis, "device_utilization.csv")
    save_report(anomalies, "playback_anomalies.csv")
    save_report(historical_revenue, "historical_platform_revenue.csv")
    save_report(revenue_forecast, "platform_revenue_forecast.csv")
    save_report(recommendations, "platform_business_recommendations.csv")

    print("\nPLATFORM ADMIN INTELLIGENCE SUMMARY")
    print("-" * 50)

    print(f"Total subscribers: {len(subscribers):,}")
    print(
        "Active subscriptions:",
        int(subscription_metrics.iloc[0]["active_subscribers"])
    )
    print(
        "Subscription MRR:",
        f'{subscription_metrics.iloc[0]["active_subscription_mrr"]:,.2f}'
    )
    print(
        "High churn-risk subscribers:",
        int((churn_analysis["churn_risk_level"] == "High").sum())
    )
    print(f"Unused devices: {int((device_analysis['device_activity_status'] == 'Unused').sum()):,}")
    print(f"Playback anomalies flagged: {len(anomalies):,}")
    print(f"Business recommendations: {len(recommendations):,}")

    print("\nReports saved in:")
    print(OUTPUT_DIR)

    print("\nPLATFORM ADMIN INTELLIGENCE COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
