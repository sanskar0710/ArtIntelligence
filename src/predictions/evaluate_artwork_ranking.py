
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FILE = (
    ROOT
    / "reports"
    / "ml"
    / "artwork_popularity_binary_test_predictions.csv"
)

df = pd.read_csv(FILE)

# Rank artworks by predicted probability.
df = df.sort_values(
    "probability_of_play",
    ascending=False
).reset_index(drop=True)

total_artworks = len(df)

total_played = (
    df["popularity_label"] == "Played"
).sum()

overall_rate = total_played / total_artworks

print("\nARTINTELLIGENCE TOP-K RANKING EVALUATION")
print("=" * 65)

print(f"Total test artworks: {total_artworks:,}")
print(f"Actual played artworks: {total_played:,}")
print(f"Overall played rate: {overall_rate:.2%}")

results = []

for percentage in [0.01, 0.03, 0.05, 0.10, 0.20]:

    k = max(1, int(total_artworks * percentage))

    top_k = df.head(k)

    actual_played = (
        top_k["popularity_label"] == "Played"
    ).sum()

    precision = actual_played / k

    recall = (
        actual_played / total_played
        if total_played > 0 else 0
    )

    lift = (
        precision / overall_rate
        if overall_rate > 0 else 0
    )

    results.append({
        "Top Percentage": f"{percentage:.0%}",
        "Artworks Selected": k,
        "Actually Played": actual_played,
        "Precision": precision,
        "Recall": recall,
        "Lift": lift,
    })

results_df = pd.DataFrame(results)

print("\nRANKING PERFORMANCE")
print("=" * 65)

print(
    results_df.to_string(
        index=False,
        formatters={
            "Precision": "{:.2%}".format,
            "Recall": "{:.2%}".format,
            "Lift": "{:.2f}x".format,
        }
    )
)

OUTPUT = ROOT / "reports" / "ml" / "artwork_ranking_evaluation.csv"

results_df.to_csv(OUTPUT, index=False)

print(f"\nEvaluation saved to: {OUTPUT}")
print("\nRANKING EVALUATION COMPLETED")
