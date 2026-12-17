
import numpy as np
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# REPRODUCIBILITY AND PROJECT PATHS
# --------------------------------------------------

np.random.seed(42)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "artworks_enriched.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "hybrid"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# PLATFORM CATEGORIES
# --------------------------------------------------

CATEGORIES = [
    "Portrait",
    "Nature & Landscape",
    "Architecture & Urban",
    "Abstract & Symbolic",
    "Historical & Religious",
    "Still Life & Objects",
    "Figurative & Genre",
    "Other"
]


# --------------------------------------------------
# LOCATION DATA
# --------------------------------------------------

LOCATION_MAP = {
    "India": [
        ("Tamil Nadu", "Chennai"),
        ("Karnataka", "Bengaluru"),
        ("Maharashtra", "Mumbai"),
        ("Delhi", "New Delhi"),
        ("Telangana", "Hyderabad")
    ],
    "USA": [
        ("California", "Los Angeles"),
        ("New York", "New York City"),
        ("Texas", "Houston"),
        ("Illinois", "Chicago")
    ],
    "UK": [
        ("England", "London"),
        ("Scotland", "Edinburgh"),
        ("England", "Manchester")
    ],
    "Canada": [
        ("Ontario", "Toronto"),
        ("British Columbia", "Vancouver"),
        ("Quebec", "Montreal")
    ],
    "Australia": [
        ("New South Wales", "Sydney"),
        ("Victoria", "Melbourne"),
        ("Queensland", "Brisbane")
    ]
}


# --------------------------------------------------
# 1. GENERATE ARTWORK OWNERS
# --------------------------------------------------

def generate_owners(n=100):

    owners = pd.DataFrame({
        "owner_id": [
            f"OWN{i:03d}" for i in range(1, n + 1)
        ],

        "owner_name": [
            f"Platform_Owner_{i}" for i in range(1, n + 1)
        ],

        "owner_country": np.random.choice(
            ["India", "USA", "UK", "Canada", "Australia"],
            n
        )
    })

    return owners


# --------------------------------------------------
# 2. PREPARE REAL WIKIART ARTWORKS
# --------------------------------------------------

def prepare_artworks(owners):

    print("Loading real WikiArt artwork catalogue...")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Artwork catalogue not found: {INPUT_FILE}"
        )

    artworks = pd.read_csv(INPUT_FILE)

    if "artwork_id" not in artworks.columns:
        raise ValueError(
            "artworks_enriched.csv must contain artwork_id."
        )

    if "platform_category" not in artworks.columns:
        raise ValueError(
            "artworks_enriched.csv must contain platform_category."
        )

    artworks = artworks.copy()

    # Simulated platform ownership relationship.
    artworks["owner_id"] = np.random.choice(
        owners["owner_id"],
        len(artworks)
    )

    # Simulated artwork upload dates.
    artworks["upload_date"] = pd.to_datetime(
        np.random.choice(
            pd.date_range(
                "2025-01-01",
                "2026-11-30"
            ),
            len(artworks)
        )
    )

    # Illustrative platform pricing assumption.
    artworks["base_rate_per_minute"] = np.round(
        np.random.uniform(0.5, 5.0, len(artworks)),
        2
    )

    # Simulated artwork quality signal.
    artworks["quality_score"] = np.round(
        np.random.uniform(1, 10, len(artworks)),
        2
    )

    # Simulated popularity signal.
    artworks["popularity_factor"] = np.round(
        np.random.lognormal(0, 0.35, len(artworks)),
        3
    )

    # Simulated engagement trend.
    artworks["engagement_trend"] = np.random.choice(
        ["Growing", "Stable", "Declining"],
        len(artworks),
        p=[0.35, 0.40, 0.25]
    )

    print(f"Loaded {len(artworks):,} real artwork records.")

    return artworks


# --------------------------------------------------
# 3. GENERATE SUBSCRIBERS
# --------------------------------------------------

def generate_subscribers(n=1000):

    countries = np.random.choice(
        list(LOCATION_MAP.keys()),
        n
    )

    locations = [
        LOCATION_MAP[country][
            np.random.randint(
                len(LOCATION_MAP[country])
            )
        ]
        for country in countries
    ]

    subscribers = pd.DataFrame({

        "subscriber_id": [
            f"SUB{i:04d}" for i in range(1, n + 1)
        ],

        "age": np.random.randint(18, 65, n),

        "subscription_type": np.random.choice(
            ["Basic", "Premium", "Family"],
            n,
            p=[0.4, 0.4, 0.2]
        ),

        "preferred_category": np.random.choice(
            CATEGORIES,
            n,
            p=[
                0.17, 0.19, 0.10, 0.12,
                0.10, 0.08, 0.14, 0.10
            ]
        ),

        "country": countries,

        "state": [
            location[0] for location in locations
        ],

        "city": [
            location[1] for location in locations
        ],

        "signup_date": pd.to_datetime(
            np.random.choice(
                pd.date_range(
                    "2025-01-01",
                    "2026-11-30"
                ),
                n
            )
        )
    })

    return subscribers


# --------------------------------------------------
# 4. GENERATE SUBSCRIPTIONS
# --------------------------------------------------

def generate_subscriptions(subscribers):

    subscriptions = subscribers[
        [
            "subscriber_id",
            "subscription_type",
            "signup_date"
        ]
    ].copy()

    subscriptions.insert(
        0,
        "subscription_id",
        [
            f"SSN{i:05d}"
            for i in range(1, len(subscriptions) + 1)
        ]
    )

    subscriptions["monthly_fee"] = (
        subscriptions["subscription_type"].map({
            "Basic": 199,
            "Premium": 399,
            "Family": 599
        })
    )

    subscriptions["subscription_status"] = np.random.choice(
        ["Active", "Cancelled", "Expired"],
        len(subscriptions),
        p=[0.75, 0.15, 0.10]
    )

    subscriptions["signup_date"] = pd.to_datetime(
        subscriptions["signup_date"]
    )

    return subscriptions


# --------------------------------------------------
# 5. GENERATE DEVICES
# --------------------------------------------------

def generate_devices(subscribers, n=1500):

    selected = subscribers.sample(
        n=n,
        replace=True
    )

    devices = pd.DataFrame({

        "device_id": [
            f"DEV{i:04d}" for i in range(1, n + 1)
        ],

        "subscriber_id": (
            selected["subscriber_id"].to_numpy()
        ),

        "device_type": np.random.choice(
            [
                "Smart TV",
                "Tablet",
                "Smart Display",
                "Mobile"
            ],
            n
        ),

        "screen_size": np.random.choice(
            [
                "Small",
                "Medium",
                "Large",
                "Extra Large"
            ],
            n
        ),

        "country": selected["country"].to_numpy(),

        "state": selected["state"].to_numpy(),

        "city": selected["city"].to_numpy()
    })

    return devices


# --------------------------------------------------
# 6. GENERATE PLAYBACK HISTORY
# --------------------------------------------------

def generate_playbacks(
    subscribers,
    artworks,
    devices,
    n=20000
):

    print("Generating simulated playback history...")

    # Randomly select devices for playback records.
    device_rows = devices.sample(
        n=n,
        replace=True
    ).reset_index(drop=True)

    # Retrieve subscriber information for each device.
    subscriber_lookup = subscribers.set_index(
        "subscriber_id"
    )

    subscriber_rows = subscriber_lookup.loc[
        device_rows["subscriber_id"]
    ].reset_index(drop=True)

    # --------------------------------------------------
    # Prepare artwork pools by platform category.
    # --------------------------------------------------

    artwork_pools = {}

    for category in CATEGORIES:

        pool = artworks[
            artworks["platform_category"] == category
        ].reset_index(drop=True)

        if len(pool) == 0:
            continue

        weights = pool["popularity_factor"].to_numpy(
            dtype=float
        )

        weights = weights / weights.sum()

        artwork_pools[category] = (
            pool,
            weights
        )

    available_categories = list(
        artwork_pools.keys()
    )

    if not available_categories:
        raise ValueError(
            "No artworks found in the configured platform categories."
        )

    # --------------------------------------------------
    # Select artworks using subscriber preferences.
    # --------------------------------------------------

    selected_records = []

    for preferred_category in subscriber_rows[
        "preferred_category"
    ]:

        if (
            preferred_category in artwork_pools
            and np.random.random() < 0.70
        ):

            category = preferred_category

        else:

            category = np.random.choice(
                available_categories
            )

        pool, weights = artwork_pools[category]

        index = np.random.choice(
            len(pool),
            p=weights
        )

        selected_records.append(
            pool.iloc[index]
        )

    selected_artworks = pd.DataFrame(
        selected_records
    ).reset_index(drop=True)

    # --------------------------------------------------
    # Generate playback timestamps across 2026.
    # --------------------------------------------------

    dates = pd.to_datetime(
        np.random.choice(
            pd.date_range(
                "2026-01-01",
                "2026-12-12"
            ),
            n
        )
    )

    # Weighted playback distribution by hour.
    hour_probabilities = np.array([
        0.01, 0.005, 0.003, 0.003, 0.005, 0.01,
        0.02, 0.03, 0.04, 0.04, 0.04, 0.04,
        0.04, 0.04, 0.04, 0.04, 0.05, 0.06,
        0.09, 0.11, 0.10, 0.08, 0.06, 0.03
    ])

    # Normalize probabilities so their sum is exactly 1.
    hour_probabilities = (
        hour_probabilities / hour_probabilities.sum()
    )

    hours = np.random.choice(
        np.arange(24),
        n,
        p=hour_probabilities
    )

    playback_timestamps = (
        dates
        + pd.to_timedelta(
            hours,
            unit="h"
        )
        + pd.to_timedelta(
            np.random.randint(0, 60, n),
            unit="m"
        )
    )

    # --------------------------------------------------
    # Generate playback duration.
    # --------------------------------------------------

    base_duration = np.random.gamma(
        shape=2.5,
        scale=5,
        size=n
    )

    duration = np.clip(
        base_duration
        * selected_artworks["quality_score"].to_numpy() / 5,
        1,
        120
    )

    # --------------------------------------------------
    # Create final playback dataset.
    # --------------------------------------------------

    playbacks = pd.DataFrame({

        "playback_id": [
            f"PLY{i:06d}" for i in range(1, n + 1)
        ],

        "subscriber_id": (
            device_rows["subscriber_id"].to_numpy()
        ),

        "device_id": (
            device_rows["device_id"].to_numpy()
        ),

        "artwork_id": (
            selected_artworks["artwork_id"].to_numpy()
        ),

        "playback_timestamp": playback_timestamps,

        "duration_minutes": np.round(
            duration,
            2
        ),

        "country": (
            device_rows["country"].to_numpy()
        ),

        "state": (
            device_rows["state"].to_numpy()
        ),

        "city": (
            device_rows["city"].to_numpy()
        )
    })

    return playbacks


# --------------------------------------------------
# 7. MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\nARTINTELLIGENCE HYBRID DATA GENERATION")
    print("=" * 50)

    owners = generate_owners()

    artworks = prepare_artworks(owners)

    subscribers = generate_subscribers()

    subscriptions = generate_subscriptions(
        subscribers
    )

    devices = generate_devices(
        subscribers
    )

    playbacks = generate_playbacks(
        subscribers,
        artworks,
        devices
    )

    datasets = {
        "owners": owners,
        "artworks": artworks,
        "subscribers": subscribers,
        "subscriptions": subscriptions,
        "devices": devices,
        "playbacks": playbacks
    }

    # Save generated datasets.
    for name, dataframe in datasets.items():

        output_file = (
            OUTPUT_DIR / f"{name}.csv"
        )

        dataframe.to_csv(
            output_file,
            index=False,
            encoding="utf-8-sig"
        )

        print(
            f"{name}: {len(dataframe):,} records saved"
        )

    print("\n" + "=" * 50)
    print("HYBRID DATA GENERATION COMPLETED")
    print("=" * 50)

    print(f"Output directory: {OUTPUT_DIR}")

    print("\nDATA SOURCE INFORMATION")
    print("----------------------")
    print("Artwork metadata: Real WikiArt catalogue")
    print("Platform operations: Simulated data")
    print("Playback history: Simulated data")
    print("Revenue assumptions: Illustrative only")


if __name__ == "__main__":
    main()
