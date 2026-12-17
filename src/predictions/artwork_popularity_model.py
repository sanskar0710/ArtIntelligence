
import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")

# =========================================================
# PATHS AND SETTINGS
# =========================================================

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data" / "hybrid"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports" / "ml"
OUTPUT_DIR = ROOT / "data" / "processed"

for folder in [MODEL_DIR, REPORT_DIR, OUTPUT_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

CUTOFF_DATE = pd.Timestamp("2026-10-31 23:59:59")
FUTURE_START = pd.Timestamp("2026-11-01")
FUTURE_END = pd.Timestamp("2026-12-31 23:59:59")

RANDOM_STATE = 42


# =========================================================
# LOAD DATA
# =========================================================

def load_data():

    print("\nLoading hybrid datasets...")

    artworks = pd.read_csv(DATA_DIR / "artworks.csv")
    playbacks = pd.read_csv(DATA_DIR / "playbacks.csv")

    artworks["upload_date"] = pd.to_datetime(
        artworks["upload_date"], errors="coerce"
    )

    playbacks["playback_timestamp"] = pd.to_datetime(
        playbacks["playback_timestamp"], errors="coerce"
    )

    playbacks["duration_minutes"] = pd.to_numeric(
        playbacks["duration_minutes"], errors="coerce"
    ).fillna(0)

    artworks["base_rate_per_minute"] = pd.to_numeric(
        artworks["base_rate_per_minute"], errors="coerce"
    )

    print(f"Artworks: {len(artworks):,}")
    print(f"Playbacks: {len(playbacks):,}")

    return artworks, playbacks


# =========================================================
# CREATE HISTORICAL FEATURES
# =========================================================

def create_features(artworks, playbacks):

    print("\nCreating historical features...")

    eligible = artworks[
        artworks["upload_date"].notna()
        & (artworks["upload_date"] <= CUTOFF_DATE)
    ].copy()

    historical = playbacks[
        playbacks["playback_timestamp"].notna()
        & (playbacks["playback_timestamp"] <= CUTOFF_DATE)
    ].copy()

    historical = historical[
        historical["artwork_id"].isin(eligible["artwork_id"])
    ].copy()

    historical["playback_date"] = (
        historical["playback_timestamp"].dt.date
    )

    summary = (
        historical.groupby("artwork_id")
        .agg(
            historical_play_count=("playback_id", "count"),
            historical_watch_minutes=("duration_minutes", "sum"),
            historical_unique_subscribers=("subscriber_id", "nunique"),
            historical_avg_duration=("duration_minutes", "mean"),
            historical_active_days=("playback_date", "nunique"),
            last_playback=("playback_timestamp", "max"),
        )
        .reset_index()
    )

    revenue = historical.merge(
        eligible[["artwork_id", "base_rate_per_minute"]],
        on="artwork_id",
        how="left",
    )

    revenue["historical_gross_revenue"] = (
        revenue["duration_minutes"]
        * revenue["base_rate_per_minute"]
    )

    revenue_summary = (
        revenue.groupby("artwork_id")["historical_gross_revenue"]
        .sum()
        .reset_index()
    )

    features = eligible.merge(
        summary,
        on="artwork_id",
        how="left",
    )

    features = features.merge(
        revenue_summary,
        on="artwork_id",
        how="left",
    )

    historical_columns = [
        "historical_play_count",
        "historical_watch_minutes",
        "historical_unique_subscribers",
        "historical_avg_duration",
        "historical_active_days",
        "historical_gross_revenue",
    ]

    features[historical_columns] = (
        features[historical_columns].fillna(0)
    )

    features["days_since_last_play"] = (
        CUTOFF_DATE - features["last_playback"]
    ).dt.total_seconds() / 86400

    features["days_since_last_play"] = (
        features["days_since_last_play"].fillna(999)
    )

    features["artwork_age_days"] = (
        CUTOFF_DATE - features["upload_date"]
    ).dt.total_seconds() / 86400

    features["historical_avg_plays_per_active_day"] = (
        features["historical_play_count"]
        / features["historical_active_days"].replace(0, np.nan)
    ).fillna(0)

    for column in ["size_x", "size_y", "width", "height", "genre_count"]:
        if column in features.columns:
            features[column] = pd.to_numeric(
                features[column], errors="coerce"
            )

    print(f"Eligible artworks: {len(features):,}")
    print(f"Historical playbacks: {len(historical):,}")

    return features


# =========================================================
# CREATE BINARY TARGET
# =========================================================

def create_target(features, playbacks):

    print("\nCreating binary popularity target...")

    future = playbacks[
        playbacks["playback_timestamp"].notna()
        & (playbacks["playback_timestamp"] >= FUTURE_START)
        & (playbacks["playback_timestamp"] <= FUTURE_END)
    ].copy()

    future_counts = (
        future.groupby("artwork_id")
        .size()
        .rename("future_play_count")
        .reset_index()
    )

    dataset = features.merge(
        future_counts,
        on="artwork_id",
        how="left",
    )

    dataset["future_play_count"] = (
        dataset["future_play_count"].fillna(0).astype(int)
    )

    # 0 = no future playbacks
    # 1 = at least one future playback
    dataset["played_in_future"] = (
        dataset["future_play_count"] > 0
    ).astype(int)

    dataset["popularity_label"] = (
        dataset["played_in_future"]
        .map({0: "Low", 1: "Played"})
    )

    print("\nTarget distribution:")
    print(dataset["popularity_label"].value_counts())

    print("\nTarget percentages:")
    print(
        (dataset["popularity_label"].value_counts(normalize=True) * 100)
        .round(2)
    )

    print(f"\nFuture playback events: {len(future):,}")

    return dataset


# =========================================================
# MODEL FEATURES
# =========================================================

def prepare_features(dataset):

    numeric = [
        "artwork_age_days",
        "base_rate_per_minute",
        "genre_count",
        "size_x",
        "size_y",
        "width",
        "height",
        "historical_play_count",
        "historical_watch_minutes",
        "historical_unique_subscribers",
        "historical_avg_duration",
        "historical_active_days",
        "historical_gross_revenue",
        "days_since_last_play",
        "historical_avg_plays_per_active_day",
    ]

    categorical = [
        "platform_category",
        "primary_genre",
        "period",
    ]

    numeric = [c for c in numeric if c in dataset.columns]
    categorical = [c for c in categorical if c in dataset.columns]

    X = dataset[numeric + categorical].copy()

    for column in categorical:
        X[column] = X[column].fillna("Unknown").astype(str)

    y = dataset["played_in_future"]

    return X, y, numeric, categorical


# =========================================================
# PREPROCESSING PIPELINE
# =========================================================

def build_pipeline(classifier, numeric, categorical):

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    preprocessing = ColumnTransformer([
        ("numeric", numeric_pipeline, numeric),
        ("categorical", categorical_pipeline, categorical),
    ])

    return Pipeline([
        ("preprocessing", preprocessing),
        ("classifier", classifier),
    ])


# =========================================================
# TRAIN AND EVALUATE
# =========================================================

def train_models(dataset):

    print("\nPreparing training data...")

    X, y, numeric, categorical = prepare_features(dataset)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    print(f"Training records: {len(X_train):,}")
    print(f"Testing records: {len(X_test):,}")

    models = {
        "Majority Baseline": DummyClassifier(
            strategy="most_frequent"
        ),

        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            max_depth=18,
            min_samples_split=5,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),

        "Extra Trees": ExtraTreesClassifier(
            n_estimators=300,
            max_depth=18,
            min_samples_split=5,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),

        "Logistic Regression": LogisticRegression(
            max_iter=1500,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        ),
    }

    results = []
    trained_models = {}

    print("\nTraining models...")

    for name, classifier in models.items():

        print(f"\nTraining {name}...")

        model = build_pipeline(
            classifier,
            numeric,
            categorical,
        )

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        probabilities = model.predict_proba(X_test)[:, 1]

        metrics = {
            "Model": name,
            "Accuracy": accuracy_score(y_test, predictions),
            "Precision": precision_score(
                y_test, predictions, zero_division=0
            ),
            "Recall": recall_score(
                y_test, predictions, zero_division=0
            ),
            "F1 Score": f1_score(
                y_test, predictions, zero_division=0
            ),
            "Balanced Accuracy": balanced_accuracy_score(
                y_test, predictions
            ),
            "ROC AUC": roc_auc_score(
                y_test, probabilities
            ),
        }

        results.append(metrics)
        trained_models[name] = model

        print(
            f"Accuracy: {metrics['Accuracy']:.4f} | "
            f"Precision: {metrics['Precision']:.4f} | "
            f"Recall: {metrics['Recall']:.4f} | "
            f"F1: {metrics['F1 Score']:.4f} | "
            f"Balanced Accuracy: {metrics['Balanced Accuracy']:.4f} | "
            f"ROC-AUC: {metrics['ROC AUC']:.4f}"
        )

    results_df = pd.DataFrame(results).sort_values(
        by=["F1 Score", "Balanced Accuracy"],
        ascending=False,
    )

    print("\nMODEL COMPARISON")
    print("=" * 90)
    print(results_df.to_string(index=False))

    # Choose by F1, not raw accuracy.
    best_name = results_df.iloc[0]["Model"]
    best_model = trained_models[best_name]

    print(f"\nBEST MODEL: {best_name}")

    predictions = best_model.predict(X_test)

    print("\nCLASSIFICATION REPORT")
    print(
        classification_report(
            y_test,
            predictions,
            target_names=["Low", "Played"],
            zero_division=0,
        )
    )

    return (
        best_name,
        best_model,
        X,
        X_test,
        y_test,
        numeric,
        categorical,
        results_df,
    )


# =========================================================
# SAVE MODEL AND OUTPUTS
# =========================================================

def save_outputs(
    dataset,
    best_name,
    best_model,
    X,
    X_test,
    y_test,
    numeric,
    categorical,
    results_df,
):

    print("\nGenerating final artwork predictions...")

    predictions = best_model.predict(X)
    probabilities = best_model.predict_proba(X)[:, 1]

    output = dataset[[
        "artwork_id",
        "artwork_title",
        "artist_name",
        "owner_id",
        "platform_category",
        "primary_genre",
        "upload_date",
        "historical_play_count",
        "historical_watch_minutes",
        "historical_unique_subscribers",
        "historical_gross_revenue",
        "future_play_count",
        "popularity_label",
    ]].copy()

    output["predicted_class"] = np.where(
        predictions == 1, "Played", "Low"
    )

    output["probability_of_play"] = probabilities

    output.to_csv(
        OUTPUT_DIR / "artwork_popularity_binary_predictions.csv",
        index=False,
    )

    # Test predictions
    test_output = dataset.loc[
        X_test.index,
        [
            "artwork_id",
            "artwork_title",
            "owner_id",
            "platform_category",
            "popularity_label",
        ],
    ].copy()

    test_output["predicted_class"] = np.where(
        best_model.predict(X_test) == 1,
        "Played",
        "Low",
    )

    test_output["probability_of_play"] = (
        best_model.predict_proba(X_test)[:, 1]
    )

    test_output.to_csv(
        REPORT_DIR / "artwork_popularity_binary_test_predictions.csv",
        index=False,
    )

    results_df.to_csv(
        REPORT_DIR / "artwork_popularity_binary_model_comparison.csv",
        index=False,
    )

    # Model bundle
    bundle = {
        "model": best_model,
        "model_name": best_name,
        "cutoff_date": str(CUTOFF_DATE),
        "future_start": str(FUTURE_START),
        "future_end": str(FUTURE_END),
        "numeric_features": numeric,
        "categorical_features": categorical,
        "target_definition": (
            "Played = at least one playback during November-December 2026; "
            "Low = zero playbacks during that period."
        ),
    }

    joblib.dump(
        bundle,
        MODEL_DIR / "artwork_popularity_binary_model.pkl",
    )

    # Feature importance
    classifier = best_model.named_steps["classifier"]

    if hasattr(classifier, "feature_importances_"):

        feature_names = (
            best_model.named_steps["preprocessing"]
            .get_feature_names_out()
        )

        importance = pd.DataFrame({
            "feature": feature_names,
            "importance": classifier.feature_importances_,
        }).sort_values("importance", ascending=False)

        importance.to_csv(
            REPORT_DIR / "artwork_popularity_binary_feature_importance.csv",
            index=False,
        )

    # Evaluation
    test_predictions = best_model.predict(X_test)
    test_probabilities = best_model.predict_proba(X_test)[:, 1]

    metrics = {
        "best_model": best_name,
        "accuracy": float(accuracy_score(y_test, test_predictions)),
        "precision": float(
            precision_score(y_test, test_predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(y_test, test_predictions, zero_division=0)
        ),
        "f1_score": float(
            f1_score(y_test, test_predictions, zero_division=0)
        ),
        "balanced_accuracy": float(
            balanced_accuracy_score(y_test, test_predictions)
        ),
        "roc_auc": float(
            roc_auc_score(y_test, test_probabilities)
        ),
        "training_records": int(len(X) - len(X_test)),
        "testing_records": int(len(X_test)),
        "eligible_artworks": int(len(dataset)),
        "played_artworks": int(dataset["played_in_future"].sum()),
        "low_artworks": int((dataset["played_in_future"] == 0).sum()),
        "data_type": "Real artwork metadata with simulated platform activity",
        "evaluation_note": (
            "Random held-out artwork split; results measure performance "
            "on the generated hybrid dataset, not real customer behaviour."
        ),
    }

    with open(
        REPORT_DIR / "artwork_popularity_binary_metrics.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metrics, file, indent=4)

    print("\nOUTPUTS SAVED")
    print("=" * 65)
    print("Model: models/artwork_popularity_binary_model.pkl")
    print(
        "Predictions: data/processed/"
        "artwork_popularity_binary_predictions.csv"
    )
    print(
        "Metrics: reports/ml/"
        "artwork_popularity_binary_metrics.json"
    )
    print("\nBINARY ARTWORK POPULARITY MODEL COMPLETED")


# =========================================================
# MAIN
# =========================================================

def main():

    print("\nARTINTELLIGENCE BINARY ARTWORK POPULARITY MODEL")
    print("=" * 65)

    artworks, playbacks = load_data()

    features = create_features(artworks, playbacks)

    dataset = create_target(features, playbacks)

    (
        best_name,
        best_model,
        X,
        X_test,
        y_test,
        numeric,
        categorical,
        results_df,
    ) = train_models(dataset)

    save_outputs(
        dataset,
        best_name,
        best_model,
        X,
        X_test,
        y_test,
        numeric,
        categorical,
        results_df,
    )


if __name__ == "__main__":
    main()
