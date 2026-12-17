
import pandas as pd
import numpy as np

from pathlib import Path

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    classification_report
)

print("Starting Model Comparison...")

# --------------------------------------------------
# 1. PATHS AND DATA
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

data = pd.read_csv(
    ROOT / "data" / "processed" / "artwork_popularity_features.csv"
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

X = data[numeric_features + categorical_features]
y = data["popularity"]

# --------------------------------------------------
# 2. TRAIN TEST SPLIT
# --------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# --------------------------------------------------
# 3. PREPROCESSING
# --------------------------------------------------

preprocessor = ColumnTransformer(
    transformers=[
        (
            "numeric",
            StandardScaler(),
            numeric_features
        ),
        (
            "category",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_features
        )
    ]
)

# --------------------------------------------------
# 4. DEFINE MODELS
# --------------------------------------------------

models = {
    "Random Forest": RandomForestClassifier(
        n_estimators=500,
        max_depth=8,
        min_samples_leaf=3,
        max_features="sqrt",
        class_weight="balanced",
        random_state=42
    ),

    "Extra Trees": ExtraTreesClassifier(
        n_estimators=500,
        max_depth=8,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=42
    ),

    "Gradient Boosting": GradientBoostingClassifier(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=2,
        random_state=42
    ),

    "Logistic Regression": LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    )
}

# --------------------------------------------------
# 5. CROSS VALIDATION
# --------------------------------------------------

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

scoring = [
    "accuracy",
    "f1_macro",
    "balanced_accuracy"
]

results = []

print("\nCROSS VALIDATION RESULTS")
print("------------------------------")

for name, estimator in models.items():

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("classifier", estimator)
        ]
    )

    scores = cross_validate(
        pipeline,
        X_train,
        y_train,
        cv=cv,
        scoring=scoring,
        n_jobs=-1
    )

    results.append({
        "Model": name,
        "CV Accuracy": scores["test_accuracy"].mean(),
        "CV Macro F1": scores["test_f1_macro"].mean(),
        "CV Balanced Accuracy": scores["test_balanced_accuracy"].mean()
    })

# --------------------------------------------------
# 6. BASELINE
# --------------------------------------------------

baseline = DummyClassifier(strategy="most_frequent")

baseline_scores = cross_validate(
    baseline,
    X_train,
    y_train,
    cv=cv,
    scoring=scoring
)

results.append({
    "Model": "Majority Baseline",
    "CV Accuracy": baseline_scores["test_accuracy"].mean(),
    "CV Macro F1": baseline_scores["test_f1_macro"].mean(),
    "CV Balanced Accuracy": baseline_scores["test_balanced_accuracy"].mean()
})

# --------------------------------------------------
# 7. DISPLAY COMPARISON
# --------------------------------------------------

comparison = pd.DataFrame(results)

comparison = comparison.sort_values(
    by="CV Macro F1",
    ascending=False
)

print(comparison.to_string(index=False))

comparison.to_csv(
    ROOT / "reports" / "popularity_model_comparison.csv",
    index=False
)

# --------------------------------------------------
# 8. FINAL TEST EVALUATION
# --------------------------------------------------

best_name = comparison.iloc[0]["Model"]

if best_name == "Majority Baseline":
    print("\nNo ML model beats the baseline in cross-validation.")
    print("Do not select the baseline as the final ML model.")

else:
    best_model = models[best_name]

    final_pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("classifier", best_model)
        ]
    )

    final_pipeline.fit(X_train, y_train)

    predictions = final_pipeline.predict(X_test)

    print("\nBEST MODEL:", best_name)
    print("------------------------------")

    print(
        "Test Accuracy:",
        round(accuracy_score(y_test, predictions), 4)
    )

    print(
        "Test Macro F1:",
        round(f1_score(y_test, predictions, average="macro"), 4)
    )

    print(
        "Test Balanced Accuracy:",
        round(balanced_accuracy_score(y_test, predictions), 4)
    )

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0
        )
    )

    print("\nFinal comparison completed.")

print("\nResults saved to reports/popularity_model_comparison.csv")
