
import json
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "artworks.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "artworks_enriched.csv"


# Map original WikiArt genres to platform categories
GENRE_MAPPING = {
    "portrait": "Portrait",
    "self-portrait": "Portrait",

    "landscape": "Nature & Landscape",
    "flower painting": "Nature & Landscape",
    "animal painting": "Nature & Landscape",
    "marina": "Nature & Landscape",

    "cityscape": "Architecture & Urban",
    "veduta": "Architecture & Urban",

    "abstract": "Abstract & Symbolic",
    "symbolic painting": "Abstract & Symbolic",

    "religious painting": "Historical & Religious",
    "history painting": "Historical & Religious",
    "mythological painting": "Historical & Religious",

    "still life": "Still Life & Objects",

    "figurative": "Figurative & Genre",
    "genre painting": "Figurative & Genre",
    "nude painting (nu)": "Figurative & Genre",
    "sketch and study": "Figurative & Genre",
    "illustration": "Figurative & Genre",
    "design": "Figurative & Genre",
    "sculpture": "Figurative & Genre"
}


def parse_genres(value):
    if pd.isna(value):
        return []

    try:
        result = json.loads(value)
        return result if isinstance(result, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def assign_category(genres):
    for genre in genres:
        category = GENRE_MAPPING.get(str(genre).strip().lower())

        if category:
            return category

    return "Other"


def main():
    print("Loading WikiArt artwork catalogue...")

    df = pd.read_csv(INPUT_FILE)

    df["genre_list"] = df["genres"].apply(parse_genres)

    df["primary_genre"] = df["genre_list"].apply(
        lambda genres: genres[0] if genres else None
    )

    df["platform_category"] = df["genre_list"].apply(
        assign_category
    )

    df["genre_count"] = df["genre_list"].apply(len)

    df.drop(columns=["genre_list"], inplace=True)

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nCATEGORY ENRICHMENT COMPLETED")
    print("-" * 40)
    print(f"Total artworks: {len(df):,}")

    print("\nPlatform category distribution:")
    print(df["platform_category"].value_counts().to_string())

    print(f"\nSaved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
