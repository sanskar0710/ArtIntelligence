
import pandas as pd
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

SYNTHETIC_DIR = PROJECT_ROOT / "data" / "synthetic"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def load_data():

    subscribers = pd.read_csv(
        SYNTHETIC_DIR / "subscribers.csv"
    )

    artworks = pd.read_csv(
        SYNTHETIC_DIR / "artworks.csv"
    )

    playbacks = pd.read_csv(
        PROCESSED_DIR / "playback_revenue.csv"
    )

    return subscribers, artworks, playbacks




def build_user_preferences(playbacks, artworks):

    # Check whether artwork category is already available
    if "category" in playbacks.columns:
        playback_details = playbacks.copy()

    else:
        # Add category only when it is missing
        playback_details = playbacks.merge(
            artworks[["artwork_id", "category"]],
            on="artwork_id",
            how="left",
            validate="many_to_one"
        )

    # Confirm that required columns exist
    required_columns = [
        "subscriber_id",
        "category",
        "duration_minutes",
        "playback_id"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in playback_details.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Calculate engagement by subscriber and category
    user_category = (
        playback_details.groupby(
            ["subscriber_id", "category"],
            as_index=False
        )
        .agg(
            total_watch_minutes=("duration_minutes", "sum"),
            total_plays=("playback_id", "count")
        )
    )

    # Calculate category preference percentage
    user_category["preference_score"] = (
        user_category["total_watch_minutes"]
        /
        user_category.groupby("subscriber_id")[
            "total_watch_minutes"
        ].transform("sum")
    )

    return user_category


def generate_recommendations(
    subscribers,
    artworks,
    playbacks,
    user_preferences,
    recommendations_per_user=5
):

    recommendations = []

    # Store previously watched artworks for every subscriber
    watched_artworks = (
        playbacks.groupby("subscriber_id")["artwork_id"]
        .apply(set)
        .to_dict()
    )

    for subscriber_id in subscribers["subscriber_id"]:

        preferences = user_preferences[
            user_preferences["subscriber_id"] == subscriber_id
        ]

        if preferences.empty:
            continue

        preferences = preferences.sort_values(
            "preference_score",
            ascending=False
        )

        watched = watched_artworks.get(
            subscriber_id,
            set()
        )

        # Rank categories according to subscriber preferences
        category_scores = dict(
            zip(
                preferences["category"],
                preferences["preference_score"]
            )
        )

        # Exclude artworks already watched by the subscriber
        candidates = artworks[
            ~artworks["artwork_id"].isin(watched)
        ].copy()

        # Score artworks using the subscriber's preferences
        candidates["recommendation_score"] = (
            candidates["category"].map(category_scores).fillna(0)
        )

        # Recommend artworks from preferred categories
        candidates = candidates[
            candidates["recommendation_score"] > 0
        ]

        candidates = candidates.sort_values(
            "recommendation_score",
            ascending=False
        )

        selected = candidates.head(
            recommendations_per_user
        )

        for _, artwork in selected.iterrows():

            recommendations.append({
                "subscriber_id": subscriber_id,
                "artwork_id": artwork["artwork_id"],
                "category": artwork["category"],
                "recommendation_score": round(
                    artwork["recommendation_score"], 4
                ),
                "recommendation_reason": (
                    f"Based on interest in {artwork['category']}"
                )
            })

    return pd.DataFrame(recommendations)


def main():

    print("Starting Personalized Recommendation Engine...")

    subscribers, artworks, playbacks = load_data()

    print("Building subscriber preferences...")

    user_preferences = build_user_preferences(
        playbacks,
        artworks
    )

    print("Generating personalized recommendations...")

    recommendations = generate_recommendations(
        subscribers,
        artworks,
        playbacks,
        user_preferences
    )

    # Save outputs
    user_preferences.to_csv(
        PROCESSED_DIR / "subscriber_preferences.csv",
        index=False
    )

    recommendations.to_csv(
        PROCESSED_DIR / "artwork_recommendations.csv",
        index=False
    )

    print("\nRECOMMENDATION ENGINE COMPLETED!")

    print(
        "Subscribers analysed:",
        user_preferences["subscriber_id"].nunique()
    )

    print(
        "Recommendations generated:",
        len(recommendations)
    )

    print("\nSample recommendations:")

    print(
        recommendations.head(10).to_string(index=False)
    )


if __name__ == "__main__":
    main()
