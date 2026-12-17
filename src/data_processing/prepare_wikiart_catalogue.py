
import json
import re
from pathlib import Path

import pandas as pd

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "wikiart_metadata.jsonl"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_text(value):
    """Clean text fields while preserving missing values."""
    if not isinstance(value, str):
        return value

    value = re.sub(r"\s+", " ", value)
    return value.strip() or None


def serialize_complex_values(df):
    """Convert lists and dictionaries into CSV-compatible JSON strings."""
    for column in df.columns:
        df[column] = df[column].apply(
            lambda value: json.dumps(value, ensure_ascii=False)
            if isinstance(value, (list, dict))
            else value
        )

    return df


def main():
    print("Loading WikiArt metadata...")

    records = []

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        for line in file:
            records.append(json.loads(line))

    df = pd.DataFrame(records)

    # Remove unnecessary image field if present
    df = df.drop(columns=["image"], errors="ignore")

    # Rename columns for consistency
    df = df.rename(columns={
        "id": "artwork_id",
        "title": "artwork_title",
        "url": "artwork_url",
        "artistUrl": "artist_url",
        "artistName": "artist_name",
        "artistId": "artist_id",
        "completitionYear": "completion_year",
        "sizeX": "size_x",
        "sizeY": "size_y"
    })

    # Clean text columns
    text_columns = [
        "artwork_title",
        "artwork_url",
        "artist_url",
        "artist_name",
        "period",
        "serie",
        "media",
        "group"
    ]

    for column in text_columns:
        if column in df.columns:
            df[column] = df[column].apply(clean_text)

    # Normalize artist names for fallback identification
    artist_names = (
        df["artist_name"]
        .fillna("")
        .str.strip()
        .str.casefold()
    )

    # Create a stable internal artist key.
    # Use source artist ID when available; otherwise use normalized name.
    df["artist_key"] = [
        f"id:{artist_id}" if pd.notna(artist_id)
        else f"name:{artist_name}"
        for artist_id, artist_name in zip(df["artist_id"], artist_names)
    ]

    # Prepare artwork catalogue
    artworks = df.drop(columns=["artist_key"])

       # Standardize known artist-name variations
    CANONICAL_ARTIST_NAMES = {
        "57726d85edc2cb3880b48e71": "Mikhail Vrubel",
        "57726d8aedc2cb3880b498fb": "Odilon Redon"
    }

    df["canonical_artist_name"] = df.apply(
        lambda row: CANONICAL_ARTIST_NAMES.get(
            row["artist_id"],
            row["artist_name"]
        ),
        axis=1
    )
    
    # Prepare unique artist catalogue
    artists = (
        df[df["artist_name"].notna()]
        .groupby("artist_key", as_index=False)
        .agg(
            artist_id=("artist_id", "first"),
            artist_name=("canonical_artist_name", "first"),
            artist_url=("artist_url", "first"),
            artwork_count=("artwork_id", "nunique")
        )
    )

    # Convert lists/dictionaries into CSV-compatible strings
    artworks = serialize_complex_values(artworks)

    # Save new catalogues
    artworks.to_csv(
        OUTPUT_DIR / "artworks.csv",
        index=False,
        encoding="utf-8-sig"
    )

    artists.to_csv(
        OUTPUT_DIR / "artists.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nCATALOGUE PREPARATION COMPLETED")
    print("-" * 40)
    print(f"Artwork records: {len(artworks):,}")
    print(f"Unique artists: {len(artists):,}")
    print(f"Artwork columns: {len(artworks.columns)}")
    print(f"Artist columns: {len(artists.columns)}")
    print(f"\nSaved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
