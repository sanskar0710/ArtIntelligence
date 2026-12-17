
import requests

API_URL = "https://datasets-server.huggingface.co/rows"

params = {
    "dataset": "asahi417/wikiart-all",
    "config": "default",
    "split": "test",
    "offset": 0,
    "length": 5
}

response = requests.get(API_URL, params=params, timeout=60)
response.raise_for_status()

data = response.json()

print("TOTAL RECORDS:", data["num_rows_total"])

print("\nAVAILABLE COLUMNS:")
for feature in data["features"]:
    print("-", feature["name"])

print("\nSAMPLE ARTWORKS:")
for item in data["rows"]:
    artwork = item["row"]

    print({
        "id": artwork.get("id"),
        "title": artwork.get("title"),
        "artist": artwork.get("artistName"),
        "artist_id": artwork.get("artistId"),
        "year": artwork.get("completionYear"),
        "genres": artwork.get("genres"),
        "styles": artwork.get("styles")
    })
