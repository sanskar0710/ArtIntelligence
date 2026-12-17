
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"

artworks = pd.read_csv(DATA_DIR / "artworks.csv")
artists = pd.read_csv(DATA_DIR / "artists.csv")

print("\nCATALOGUE QUALITY REPORT")
print("=" * 45)

print("\n1. RECORD COUNTS")
print(f"Artworks: {len(artworks):,}")
print(f"Artists: {len(artists):,}")

print("\n2. DUPLICATE CHECKS")
print(f"Duplicate artwork IDs: {artworks['artwork_id'].duplicated().sum()}")
print(f"Duplicate artist IDs: {artists['artist_id'].dropna().duplicated().sum()}")

print("\n3. MISSING VALUES — ARTWORKS")
for column in ["artwork_id", "artwork_title", "artist_id",
               "artist_name", "completion_year", "genres", "styles"]:
    if column in artworks.columns:
        missing = artworks[column].isna().sum()
        percentage = missing / len(artworks) * 100
        print(f"{column}: {missing:,} ({percentage:.2f}%)")

print("\n4. MISSING VALUES — ARTISTS")
for column in ["artist_name", "artist_url"]:
    if column in artists.columns:
        missing = artists[column].isna().sum()
        print(f"{column}: {missing:,}")

print("\n5. ARTIST CATALOGUE CHECK")
print(f"Total artworks represented by artists: {artists['artwork_count'].sum():,}")
print(f"Artists with zero artworks: {(artists['artwork_count'] == 0).sum()}")

print("\n6. YEAR INFORMATION")
valid_years = pd.to_numeric(
    artworks["completion_year"], errors="coerce"
).dropna()

print(f"Artworks with year: {len(valid_years):,}")
print(f"Artworks without year: {artworks['completion_year'].isna().sum():,}")

print("\n7. SAMPLE ARTWORKS")
print(
    artworks[["artwork_title", "artist_name", "completion_year"]]
    .head(5)
    .to_string(index=False)
)

print("\nQUALITY CHECK COMPLETED")
