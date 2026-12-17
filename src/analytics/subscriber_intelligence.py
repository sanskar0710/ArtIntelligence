
import pandas as pd
import numpy as np
from pathlib import Path


# ==================================================
# PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "hybrid"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "subscriber_intelligence"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TOP_N = 10


# ==================================================
# LOAD DATA
# ==================================================

def load_data():

    print("\nLoading subscriber intelligence datasets...")

    subscribers = pd.read_csv(DATA_DIR / "subscribers.csv")
    playbacks = pd.read_csv(DATA_DIR / "playbacks.csv")
    artworks = pd.read_csv(DATA_DIR / "artworks.csv")

    playbacks["playback_timestamp"] = pd.to_datetime(
        playbacks["playback_timestamp"],
        errors="coerce"
    )

    playbacks["duration_minutes"] = pd.to_numeric(
        playbacks["duration_minutes"],
        errors="coerce"
    ).fillna(0)

    for column in ["quality_score", "popularity_factor"]:
        artworks[column] = pd.to_numeric(
            artworks[column],
            errors="coerce"
        ).fillna(0)

    print(f"Subscribers loaded: {len(subscribers):,}")
    print(f"Playbacks loaded: {len(playbacks):,}")
    print(f"Artworks loaded: {len(artworks):,}")

    return subscribers, playbacks, artworks


# ==================================================
# SUBSCRIBER ENGAGEMENT ANALYSIS
# ==================================================

def calculate_engagement(subscribers, playbacks):

    print("\nAnalyzing subscriber engagement...")

    engagement = playbacks.groupby(
        "subscriber_id"
    ).agg(
        total_playbacks=("playback_id", "count"),
        total_watch_minutes=("duration_minutes", "sum"),
        average_watch_minutes=("duration_minutes", "mean"),
        unique_artworks=("artwork_id", "nunique"),
        last_playback=("playback_timestamp", "max")
    ).reset_index()

    engagement = subscribers[
        ["subscriber_id", "subscription_type", "preferred_category"]
    ].merge(
        engagement,
        on="subscriber_id",
        how="left"
    )

    numeric_columns = [
        "total_playbacks",
        "total_watch_minutes",
        "average_watch_minutes",
        "unique_artworks"
    ]

    engagement[numeric_columns] = (
        engagement[numeric_columns].fillna(0)
    )

    engagement["engagement_level"] = "Low"

    if engagement["total_playbacks"].nunique() > 1:

        low_threshold = engagement["total_playbacks"].quantile(0.33)
        high_threshold = engagement["total_playbacks"].quantile(0.66)

        engagement.loc[
            engagement["total_playbacks"] > low_threshold,
            "engagement_level"
        ] = "Moderate"

        engagement.loc[
            engagement["total_playbacks"] > high_threshold,
            "engagement_level"
        ] = "High"

    engagement.loc[
        engagement["total_playbacks"] == 0,
        "engagement_level"
    ] = "Inactive"

    return engagement


# ==================================================
# CATEGORY PREFERENCE ANALYSIS
# ==================================================

def calculate_category_preferences(
    subscribers,
    playbacks,
    artworks
):

    print("\nLearning subscriber category preferences...")

    playback_artworks = playbacks.merge(
        artworks[
            ["artwork_id", "platform_category", "artist_name"]
        ],
        on="artwork_id",
        how="left",
        validate="many_to_one"
    )

    category_history = playback_artworks.groupby(
        ["subscriber_id", "platform_category"]
    ).agg(
        category_playbacks=("playback_id", "count"),
        category_watch_minutes=("duration_minutes", "sum")
    ).reset_index()

    # Calculate category preference score from actual behaviour.
    category_history["behaviour_score"] = (
        category_history.groupby("subscriber_id")[
            "category_playbacks"
        ].transform(
            lambda x: x / x.sum() if x.sum() else 0
        )
    )

    declared_preferences = subscribers[
        ["subscriber_id", "preferred_category"]
    ].rename(
        columns={"preferred_category": "platform_category"}
    )

    declared_preferences["declared_preference_score"] = 1.0

    profiles = category_history.merge(
        declared_preferences,
        on=["subscriber_id", "platform_category"],
        how="outer"
    )

    profiles["category_playbacks"] = (
        profiles["category_playbacks"].fillna(0)
    )

    profiles["category_watch_minutes"] = (
        profiles["category_watch_minutes"].fillna(0)
    )

    profiles["behaviour_score"] = (
        profiles["behaviour_score"].fillna(0)
    )

    profiles["declared_preference_score"] = (
        profiles["declared_preference_score"].fillna(0)
    )

    profiles["preference_score"] = (
        0.70 * profiles["behaviour_score"]
        + 0.30 * profiles["declared_preference_score"]
    )

    profiles = profiles.sort_values(
        ["subscriber_id", "preference_score"],
        ascending=[True, False]
    )

    return profiles


# ==================================================
# ARTIST AFFINITY
# ==================================================

def calculate_artist_affinity(playbacks, artworks):

    print("\nAnalyzing favourite artists...")

    history = playbacks.merge(
        artworks[["artwork_id", "artist_name"]],
        on="artwork_id",
        how="left",
        validate="many_to_one"
    )

    affinity = history.groupby(
        ["subscriber_id", "artist_name"]
    ).agg(
        artist_playbacks=("playback_id", "count"),
        artist_watch_minutes=("duration_minutes", "sum")
    ).reset_index()

    affinity["artist_score"] = (
        affinity.groupby("subscriber_id")[
            "artist_playbacks"
        ].transform(
            lambda x: x / x.max() if x.max() else 0
        )
    )

    return affinity


# ==================================================
# PERSONALIZED ARTWORK RECOMMENDATIONS
# ==================================================

def generate_recommendations(
    subscribers,
    playbacks,
    artworks,
    category_profiles,
    artist_affinity
):

    print("\nGenerating personalized artwork recommendations...")

    artwork_catalogue = artworks.copy()

    # Normalize quality and popularity for recommendation scoring.
    for column in ["quality_score", "popularity_factor"]:

        minimum = artwork_catalogue[column].min()
        maximum = artwork_catalogue[column].max()

        if maximum > minimum:
            artwork_catalogue[column + "_normalized"] = (
                (artwork_catalogue[column] - minimum)
                / (maximum - minimum)
            )
        else:
            artwork_catalogue[column + "_normalized"] = 0.5

    artwork_catalogue["quality_score_normalized"] = (
        artwork_catalogue["quality_score_normalized"].clip(0, 1)
    )

    artwork_catalogue["popularity_factor_normalized"] = (
        artwork_catalogue["popularity_factor_normalized"].clip(0, 1)
    )

    watched_artworks = playbacks.groupby(
        "subscriber_id"
    )["artwork_id"].apply(set).to_dict()

    category_lookup = {
        subscriber_id: group.set_index("platform_category")[
            "preference_score"
        ].to_dict()
        for subscriber_id, group in category_profiles.groupby(
            "subscriber_id"
        )
    }

    artist_lookup = {
        subscriber_id: group.set_index("artist_name")[
            "artist_score"
        ].to_dict()
        for subscriber_id, group in artist_affinity.groupby(
            "subscriber_id"
        )
    }

    recommendations = []

    for subscriber in subscribers.itertuples(index=False):

        subscriber_id = subscriber.subscriber_id

        declared_category = subscriber.preferred_category

        category_scores = category_lookup.get(
            subscriber_id, {}
        )

        artist_scores = artist_lookup.get(
            subscriber_id, {}
        )

        # Select the subscriber's strongest categories.
        preferred_categories = sorted(
            category_scores,
            key=category_scores.get,
            reverse=True
        )[:3]

        if declared_category not in preferred_categories:
            preferred_categories.insert(0, declared_category)

        candidates = artwork_catalogue[
            artwork_catalogue["platform_category"].isin(
                preferred_categories
            )
        ].copy()

        already_watched = watched_artworks.get(
            subscriber_id, set()
        )

        candidates = candidates[
            ~candidates["artwork_id"].isin(already_watched)
        ].copy()

        if candidates.empty:
            continue

        candidates["category_score"] = (
            candidates["platform_category"]
            .map(category_scores)
            .fillna(0)
        )

        candidates["artist_score"] = (
            candidates["artist_name"]
            .map(artist_scores)
            .fillna(0)
        )

        # Weighted recommendation score.
        candidates["recommendation_score"] = (
            0.45 * candidates["category_score"]
            + 0.20 * candidates["artist_score"]
            + 0.20 * candidates["popularity_factor_normalized"]
            + 0.15 * candidates["quality_score_normalized"]
        )

        candidates = candidates.sort_values(
            "recommendation_score",
            ascending=False
        ).head(TOP_N)

        for rank, artwork in enumerate(
            candidates.itertuples(index=False),
            start=1
        ):

            if artwork.artist_score > 0:
                reason = "Based on your favourite artist and category"
            elif artwork.category_score > 0:
                reason = "Based on your category preferences"
            else:
                reason = "Popular and highly rated artwork"

            recommendations.append({

                "subscriber_id": subscriber_id,
                "recommendation_rank": rank,
                "artwork_id": artwork.artwork_id,
                "artwork_title": artwork.artwork_title,
                "artist_name": artwork.artist_name,
                "platform_category": artwork.platform_category,
                "primary_genre": artwork.primary_genre,
                "styles": artwork.styles,
                "recommendation_score": round(
                    artwork.recommendation_score, 4
                ),
                "recommendation_reason": reason

            })

    return pd.DataFrame(recommendations)


# ==================================================
# CATEGORY DISCOVERY
# ==================================================

def calculate_category_discovery(
    playbacks,
    artworks
):

    print("\nAnalyzing platform-wide content discovery...")

    discovery = playbacks.merge(
        artworks[
            ["artwork_id", "platform_category", "primary_genre"]
        ],
        on="artwork_id",
        how="left",
        validate="many_to_one"
    )

    result = discovery.groupby(
        ["platform_category", "primary_genre"]
    ).agg(
        total_playbacks=("playback_id", "count"),
        unique_subscribers=("subscriber_id", "nunique"),
        total_watch_minutes=("duration_minutes", "sum")
    ).reset_index()

    return result.sort_values(
        "total_playbacks",
        ascending=False
    )


# ==================================================
# MAIN EXECUTION
# ==================================================

def main():

    print("\nARTINTELLIGENCE SUBSCRIBER INTELLIGENCE ENGINE")
    print("=" * 55)

    subscribers, playbacks, artworks = load_data()

    engagement = calculate_engagement(
        subscribers,
        playbacks
    )

    category_profiles = calculate_category_preferences(
        subscribers,
        playbacks,
        artworks
    )

    artist_affinity = calculate_artist_affinity(
        playbacks,
        artworks
    )

    recommendations = generate_recommendations(
        subscribers,
        playbacks,
        artworks,
        category_profiles,
        artist_affinity
    )

    category_discovery = calculate_category_discovery(
        playbacks,
        artworks
    )

    outputs = {
        "subscriber_engagement_summary.csv": engagement,
        "subscriber_category_preferences.csv": category_profiles,
        "subscriber_artist_affinity.csv": artist_affinity,
        "personalized_recommendations.csv": recommendations,
        "category_discovery_analysis.csv": category_discovery
    }

    print("\nExporting subscriber intelligence reports...")

    for filename, dataframe in outputs.items():

        dataframe.to_csv(
            OUTPUT_DIR / filename,
            index=False
        )

        print(
            f"Saved: {filename} "
            f"({len(dataframe):,} records)"
        )

    print("\nSUBSCRIBER INTELLIGENCE SUMMARY")
    print("-" * 45)

    print(f"Total subscribers: {len(subscribers):,}")

    print(
        f"Subscribers with playback history: "
        f"{playbacks['subscriber_id'].nunique():,}"
    )

    print(
        f"Total recommendations generated: "
        f"{len(recommendations):,}"
    )

    print(
        f"Average recommendations per subscriber: "
        f"{len(recommendations) / len(subscribers):.2f}"
    )

    print(
        f"Highly engaged subscribers: "
        f"{(engagement['engagement_level'] == 'High').sum():,}"
    )

    print("\nReports saved in:")
    print(OUTPUT_DIR)

    print("\nSUBSCRIBER INTELLIGENCE COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
