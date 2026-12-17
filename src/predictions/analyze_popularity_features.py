
import pandas as pd
import joblib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

model = joblib.load(
    PROJECT_ROOT / "models" / "artwork_popularity_model.pkl"
)

features = pd.read_csv(
    PROJECT_ROOT / "data" / "processed" / "artwork_popularity_features.csv"
)

numeric_features = [
    "base_rate_per_minute",
    "artwork_age_days",
    "historical_play_count",
    "historical_watch_minutes",
    "historical_unique_subscribers",
    "historical_avg_duration",
    "historical_gross_revenue",
    "historical_active_days",
    "historical_avg_plays_per_active_day",
    "days_since_last_play"
]

categorical_features = ["category"]

preprocessor = model.named_steps["preprocessor"]
classifier = model.named_steps["classifier"]

encoded_categories = (
    preprocessor
    .named_transformers_["category"]
    .get_feature_names_out(categorical_features)
)

all_feature_names = numeric_features + list(encoded_categories)

importance = pd.DataFrame({
    "feature": all_feature_names,
    "importance": classifier.feature_importances_
})

importance = importance.sort_values(
    by="importance",
    ascending=False
)

print("\nFEATURE IMPORTANCE")
print("------------------------------")
print(importance.to_string(index=False))

importance.to_csv(
    PROJECT_ROOT / "reports" / "artwork_feature_importance.csv",
    index=False
)

print("\nFeature importance report saved successfully.")
