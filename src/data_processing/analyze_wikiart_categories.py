
import pandas as pd
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FILE_PATH = PROJECT_ROOT / "data" / "processed" / "artworks.csv"

df = pd.read_csv(FILE_PATH)

print("\nWIKIART CATEGORY ANALYSIS")
print("=" * 45)

for column in ["genres", "styles", "period", "media"]:
    print(f"\nTOP VALUES IN {column.upper()}")

    values = (
        df[column]
        .dropna()
        .astype(str)
        .apply(lambda x: json.loads(x) if x.startswith("[") else [x])
    )

    flattened = [
        item
        for row in values
        for item in row
    ]

    counts = pd.Series(flattened).value_counts().head(20)

    print(counts.to_string())

print("\nTOTAL ARTWORKS:", len(df))
print("TOTAL ARTISTS:", df["artist_name"].nunique())
