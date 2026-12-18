
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Only approved, current project data locations.
DATASET_DIRECTORIES = [
    PROJECT_ROOT / "data" / "hybrid",
    PROJECT_ROOT / "reports" / "revenue",
    PROJECT_ROOT / "reports" / "subscriber_intelligence",
    PROJECT_ROOT / "reports" / "platform_admin_intelligence",
    PROJECT_ROOT / "reports" / "artwork_owner_intelligence",
    PROJECT_ROOT / "reports" / "ml",
]

# Explicitly approved processed prediction dataset.
APPROVED_PROCESSED_FILES = [
    PROJECT_ROOT / "data" / "processed"
    / "artwork_popularity_oof_predictions.csv",
]


# --------------------------------------------------
# DATASET DESCRIPTIONS
# --------------------------------------------------

DATASET_DESCRIPTIONS = {
    "subscribers": "Platform subscriber profiles.",
    "artworks": "Hybrid artwork catalogue and artwork attributes.",
    "owners": "Artwork owner profiles.",
    "playbacks": "Simulated artwork playback activity.",
    "devices": "Subscriber device information.",
    "subscriptions": "Subscriber subscription records.",

    "playback_revenue": "Individual playback revenue records.",
    "artwork_performance": "Artwork-level revenue and performance.",
    "owner_revenue_summary": "Artwork owner revenue summary.",
    "monthly_playback_revenue": "Monthly playback revenue trends.",
    "regional_revenue": "Revenue by geographical region.",
    "category_revenue": "Revenue by artwork category.",
    "subscription_revenue_summary": "Subscription revenue by plan and status.",

    "subscriber_engagement_summary": "Subscriber engagement metrics.",
    "subscriber_category_preferences": "Subscriber category preferences.",
    "subscriber_artist_affinity": "Subscriber affinity for artists.",
    "personalized_recommendations": "Personalized artwork recommendations.",
    "category_discovery_analysis": "Artwork category discovery analysis.",

    "subscriber_activity_segments": "Subscriber activity segments.",
    "subscription_performance": "Subscription performance analysis.",
    "subscription_status_summary": "Subscription status distribution.",
    "platform_subscription_metrics": "Overall platform subscription metrics.",
    "subscriber_churn_risk": "Subscriber churn risk assessments.",
    "subscription_upgrade_opportunities": "Potential subscription upgrades.",
    "device_utilization": "Device utilization analysis.",
    "playback_anomalies": "Unusual playback activity records.",
    "historical_platform_revenue": "Historical platform revenue.",
    "platform_revenue_forecast": "Platform revenue forecasts.",
    "platform_business_recommendations": "Platform business recommendations.",

    "owner_performance": "Artwork owner performance metrics.",
    "artwork_performance_details": "Detailed artwork performance.",
    "top_performing_artworks": "Top-performing artwork records.",
    "underperforming_artworks": "Underperforming artwork records.",
    "monthly_owner_earnings": "Monthly artwork owner earnings.",
    "owner_earnings_forecast": "Forecasted owner earnings.",
    "owner_geographical_performance": "Owner geographical performance.",
    "owner_hourly_performance": "Hourly owner performance.",
    "owner_daily_performance": "Daily owner performance.",
    "owner_business_recommendations": "Owner business recommendations.",

    "artwork_ranking_evaluation": "Artwork ranking evaluation metrics.",
    "artwork_popularity_oof_predictions": (
        "Out-of-fold artwork popularity predictions."
    ),
}


# --------------------------------------------------
# BUILD APPROVED DATASET REGISTRY
# --------------------------------------------------

def build_dataset_registry():
    registry = {}

    for directory in DATASET_DIRECTORIES:

        if not directory.exists():
            continue

        for file_path in sorted(directory.glob("*.csv")):

            dataset_id = (
                file_path.relative_to(PROJECT_ROOT)
                .with_suffix("")
                .as_posix()
                .replace("/", ".")
            )

            registry[dataset_id] = {
                "path": file_path,
                "name": file_path.stem,
                "description": DATASET_DESCRIPTIONS.get(
                    file_path.stem,
                    f"Project analytics dataset: {file_path.stem}"
                ),
                "source": file_path.parent.name,
            }

    for file_path in APPROVED_PROCESSED_FILES:

        if file_path.exists():

            dataset_id = (
                file_path.relative_to(PROJECT_ROOT)
                .with_suffix("")
                .as_posix()
                .replace("/", ".")
            )

            registry[dataset_id] = {
                "path": file_path,
                "name": file_path.stem,
                "description": DATASET_DESCRIPTIONS.get(
                    file_path.stem,
                    file_path.stem
                ),
                "source": "processed_predictions",
            }

    return registry


DATASET_REGISTRY = build_dataset_registry()


# --------------------------------------------------
# LOAD APPROVED DATASETS
# --------------------------------------------------

def load_dataset(dataset_id):

    if dataset_id not in DATASET_REGISTRY:
        raise ValueError(
            f"Dataset is not approved: {dataset_id}"
        )

    file_path = DATASET_REGISTRY[dataset_id]["path"]

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    return pd.read_csv(file_path)


# --------------------------------------------------
# DATASET CATALOGUE FOR AI INTERPRETATION
# --------------------------------------------------


def get_dataset_catalog():

    catalog = []

    for dataset_id, metadata in DATASET_REGISTRY.items():

        try:
            # Read a small sample to inspect the real schema.
            sample = pd.read_csv(
                metadata["path"],
                nrows=5
            )

            # Read column names and data types.
            dtypes = {
                column: str(dtype)
                for column, dtype in sample.dtypes.items()
            }

            # Capture representative values for categorical columns.
            column_details = {}

            for column in sample.columns:

                values = (
                    sample[column]
                    .dropna()
                    .astype(str)
                    .unique()
                    .tolist()
                )

                column_details[column] = {
                    "dtype": dtypes[column],
                    "sample_values": values[:3]
                }

            catalog.append({
                "dataset_id": dataset_id,
                "name": metadata["name"],
                "description": metadata["description"],
                "columns": list(sample.columns),
                "column_details": column_details,
                "source": metadata["source"]
            })

        except Exception as error:

            catalog.append({
                "dataset_id": dataset_id,
                "name": metadata["name"],
                "description": metadata["description"],
                "columns": [],
                "column_details": {},
                "source": metadata["source"],
                "error": str(error)
            })

    return catalog



# --------------------------------------------------
# DATASET REGISTRY SUMMARY
# --------------------------------------------------

def get_registry_summary():

    return {
        "total_datasets": len(DATASET_REGISTRY),
        "datasets": list(DATASET_REGISTRY.keys()),
    }
