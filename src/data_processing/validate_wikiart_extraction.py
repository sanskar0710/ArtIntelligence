import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FILE_PATH = PROJECT_ROOT / "data" / "raw" / "wikiart_metadata.jsonl"

total = 0
unique_ids = set()
duplicate_ids = 0
missing_ids = 0
invalid_rows = 0
samples = []

with open(FILE_PATH, "r", encoding="utf-8") as file:
    for line in file:
        try:
            record = json.loads(line)
            total += 1

            artwork_id = record.get("id")

            if not artwork_id:
                missing_ids += 1
            elif artwork_id in unique_ids:
                duplicate_ids += 1
            else:
                unique_ids.add(artwork_id)

            if len(samples) < 3:
                samples.append(record)

        except json.JSONDecodeError:
            invalid_rows += 1

print("\nWIKIART EXTRACTION VALIDATION")
print("-" * 35)
print(f"Total records: {total:,}")
print(f"Unique artwork IDs: {len(unique_ids):,}")
print(f"Duplicate IDs: {duplicate_ids}")
print(f"Missing IDs: {missing_ids}")
print(f"Invalid JSON rows: {invalid_rows}")
print(f"File size: {FILE_PATH.stat().st_size / (1024 * 1024):.2f} MB")

print("\nSAMPLE ARTWORK RECORDS")
for record in samples:
    print(f"\nTitle: {record.get('title')}")
    print(f"Artist: {record.get('artistName')}")
    print(f"Year: {record.get('completitionYear')}")
    print(f"Genres: {record.get('genres')}")