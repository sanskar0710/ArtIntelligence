
import json
import time
from pathlib import Path

import requests

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "wikiart_metadata.jsonl"

# Hugging Face API
API_URL = "https://datasets-server.huggingface.co/rows"

PARAMS = {
    "dataset": "asahi417/wikiart-all",
    "config": "default",
    "split": "test"
}

BATCH_SIZE = 100
MAX_RETRIES = 5

# Exclude image to avoid downloading image payloads
COLUMNS = [
    "id",
    "title",
    "url",
    "artistUrl",
    "artistName",
    "artistId",
    "completitionYear",
    "dictionaries",
    "location",
    "period",
    "serie",
    "genres",
    "styles",
    "media",
    "sizeX",
    "sizeY",
    "diameter",
    "galleries",
    "tags",
    "description",
    "width",
    "height",
    "group"
]


def get_existing_count():

    if not OUTPUT_FILE.exists():
        return 0

    with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
        return sum(1 for line in file if line.strip())


def fetch_batch(session, offset, length):

    params = {
        **PARAMS,
        "offset": offset,
        "length": length
    }

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            response = session.get(
                API_URL,
                params=params,
                timeout=90
            )

            if response.status_code == 429:
                wait = min(attempt * 10, 60)
                print(f"Rate limited. Waiting {wait} seconds...")
                time.sleep(wait)
                continue

            response.raise_for_status()
            return response.json()

        except requests.RequestException as error:

            print(f"Attempt {attempt} failed: {error}")

            if attempt == MAX_RETRIES:
                raise

            time.sleep(attempt * 5)

    raise RuntimeError(f"Could not retrieve offset {offset}")


def main():

    session = requests.Session()

    # Discover actual dataset size
    first_batch = fetch_batch(session, 0, 1)
    total_records = first_batch["num_rows_total"]

    existing_count = get_existing_count()

    if existing_count > total_records:
        raise ValueError("Existing extraction exceeds dataset size.")

    print(f"Total WikiArt records: {total_records:,}")
    print(f"Previously extracted: {existing_count:,}")

    offset = existing_count

    with open(OUTPUT_FILE, "a", encoding="utf-8") as file:

        while offset < total_records:

            length = min(
                BATCH_SIZE,
                total_records - offset
            )

            data = fetch_batch(session, offset, length)
            rows = data.get("rows", [])

            if not rows:
                raise RuntimeError(f"No records at offset {offset}")

            for item in rows:

                source = item["row"]

                record = {
                    column: source.get(column)
                    for column in COLUMNS
                }

                file.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

            file.flush()

            offset += len(rows)

            print(
                f"Progress: {offset:,}/{total_records:,}"
            )

            time.sleep(0.5)

    session.close()

    print("\nWikiArt extraction completed!")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
