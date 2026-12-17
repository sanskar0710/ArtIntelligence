
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"

artworks = pd.read_csv(DATA_DIR / "artworks.csv")

id_name_counts = (
    artworks.groupby("artist_id")["artist_name"]
    .nunique()
)

conflicting_ids = id_name_counts[id_name_counts > 1].index

print("\nARTIST NAME CONFLICT DETAILS")
print("=" * 55)

for artist_id in conflicting_ids:

    records = artworks[
        artworks["artist_id"] == artist_id
    ]

    print(f"\nArtist ID: {artist_id}")
    print(f"Artwork count: {len(records)}")

    print("\nAssociated artist names:")
    print(records["artist_name"].value_counts().to_string())

    print("\nSample artworks:")
    print(
        records[
            ["artwork_title", "artist_name", "artist_url"]
        ].head(5).to_string(index=False)
    )

print("\nINSPECTION COMPLETED")
