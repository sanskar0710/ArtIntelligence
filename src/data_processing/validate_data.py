
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "synthetic"

EXPECTED_FILES = {
    "subscribers": 1000,
    "owners": 100,
    "artworks": 500,
    "devices": 1500,
    "playbacks": 20000
}


def main():
    datasets = {}

    print("\nARTINTELLIGENCE DATA QUALITY REPORT")
    print("=" * 55)

    # Check files and record counts
    for name, expected_count in EXPECTED_FILES.items():
        file_path = DATA_DIR / f"{name}.csv"

        if not file_path.exists():
            print(f"ERROR: {name}.csv is missing!")
            return

        df = pd.read_csv(file_path)
        datasets[name] = df

        print(f"\n{name.upper()}")
        print(f"Records: {len(df)}")
        print(f"Expected: {expected_count}")
        print(f"Missing values: {df.isnull().sum().sum()}")
        print(f"Duplicate rows: {df.duplicated().sum()}")

        if len(df) != expected_count:
            print("WARNING: Record count mismatch!")

    # Check primary key uniqueness
    primary_keys = {
        "subscribers": "subscriber_id",
        "owners": "owner_id",
        "artworks": "artwork_id",
        "devices": "device_id",
        "playbacks": "playback_id"
    }

    print("\nPRIMARY KEY VALIDATION")
    print("-" * 55)

    for name, key in primary_keys.items():
        duplicates = datasets[name][key].duplicated().sum()
        print(f"{name}: {duplicates} duplicate IDs")

    # Check foreign key references
    checks = [
        ("devices", "subscriber_id", "subscribers", "subscriber_id"),
        ("artworks", "owner_id", "owners", "owner_id"),
        ("playbacks", "subscriber_id", "subscribers", "subscriber_id"),
        ("playbacks", "device_id", "devices", "device_id"),
        ("playbacks", "artwork_id", "artworks", "artwork_id")
    ]

    print("\nRELATIONSHIP VALIDATION")
    print("-" * 55)

    for child, child_col, parent, parent_col in checks:
        invalid = ~datasets[child][child_col].isin(
            datasets[parent][parent_col]
        )
        print(f"{child}.{child_col}: {invalid.sum()} invalid references")

    print("\nDATA QUALITY CHECK COMPLETED!")


if __name__ == "__main__":
    main()
