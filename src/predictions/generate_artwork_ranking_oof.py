
import pandas as pd
import numpy as np

from pathlib import Path
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    f1_score,
    balanced_accuracy_score,
)

from artwork_popularity_model import (
    load_data,
    create_features,
    create_target,
    prepare_features,
    build_pipeline,
)

ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = ROOT / "reports" / "ml"
OUTPUT_DIR = ROOT / "data" / "processed"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():

    print("\nARTINTELLIGENCE OUT-OF-FOLD ARTWORK RANKING")
    print("=" * 65)

    # Rebuild the same dataset and features.
    artworks, playbacks = load_data()

    features = create_features(artworks, playbacks)

    dataset = create_target(features, playbacks)

    X, y, numeric, categorical = prepare_features(dataset)

    print("\nCreating five-fold out-of-fold predictions...")

    classifier = ExtraTreesClassifier(
        n_estimators=300,
        max_depth=18,
        min_samples_split=5,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )

    model = build_pipeline(
        classifier,
        numeric,
        categorical,
    )

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=42,
    )

    # Every artwork receives a score from a model
    # that did not train on that artwork.
    probabilities = cross_val_predict(
        model,
        X,
        y,
        cv=cv,
        method="predict_proba",
        n_jobs=1,
    )[:, 1]

    predictions = (probabilities >= 0.5).astype(int)

    output = dataset[
        [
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
        ]
    ].copy()

    output["probability_of_play"] = probabilities

    output["predicted_class"] = np.where(
        predictions == 1,
        "Played",
        "Low",
    )

    output["ranking_position"] = (
        output["probability_of_play"]
        .rank(method="first", ascending=False)
        .astype(int)
    )

    output["ranking_percentile"] = (
        1 - (output["ranking_position"] - 1) / len(output)
    ) * 100

    output = output.sort_values(
        "ranking_position"
    )

    output_file = (
        OUTPUT_DIR / "artwork_popularity_oof_predictions.csv"
    )

    output.to_csv(output_file, index=False)

    print("\nOUT-OF-FOLD EVALUATION")
    print("=" * 65)

    print(
        "ROC-AUC:",
        round(roc_auc_score(y, probabilities), 4),
    )

    print(
        "Average Precision:",
        round(average_precision_score(y, probabilities), 4),
    )

    print(
        "F1 Score:",
        round(f1_score(y, predictions, zero_division=0), 4),
    )

    print(
        "Balanced Accuracy:",
        round(balanced_accuracy_score(y, predictions), 4),
    )

    print("\nTOP-K RANKING PERFORMANCE")

    total_played = int(y.sum())
    total_artworks = len(y)

    for percentage in [0.01, 0.03, 0.05, 0.10, 0.20]:

        k = max(1, int(total_artworks * percentage))

        top_k = output.head(k)

        actual_played = (
            top_k["popularity_label"] == "Played"
        ).sum()

        precision = actual_played / k

        recall = (
            actual_played / total_played
            if total_played else 0
        )

        overall_rate = total_played / total_artworks

        lift = (
            precision / overall_rate
            if overall_rate else 0
        )

        print(
            f"Top {percentage:>5.0%} | "
            f"Artworks: {k:>6,} | "
            f"Precision: {precision:>7.2%} | "
            f"Recall: {recall:>7.2%} | "
            f"Lift: {lift:>5.2f}x"
        )

    print("\nOUTPUT SAVED:")
    print(output_file)

    print("\nOUT-OF-FOLD RANKING COMPLETED")


if __name__ == "__main__":
    main()
