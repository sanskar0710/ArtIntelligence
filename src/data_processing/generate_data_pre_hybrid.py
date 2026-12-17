
import numpy as np
import pandas as pd
from pathlib import Path

# Reproducible synthetic data
np.random.seed(42)

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "synthetic"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# Location mapping: Country -> State -> City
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



def generate_subscribers(n=1000):

    countries = np.random.choice(
        ["India", "USA", "UK", "Canada", "Australia"],
        n
    )

    locations = [
        LOCATION_MAP[country][
            np.random.randint(len(LOCATION_MAP[country]))
        ]
        for country in countries
    ]

    categories = [
        "Nature",
        "Abstract",
        "Architecture",
        "Portrait",
        "Digital Art"
    ]

    preferred_categories = np.random.choice(
        categories,
        n,
        p=[0.20, 0.18, 0.17, 0.20, 0.25]
    )

    return pd.DataFrame({
        "subscriber_id": [
            f"SUB{i:04d}" for i in range(1, n + 1)
        ],

        "age": np.random.randint(18, 65, n),

        "subscription_type": np.random.choice(
            ["Basic", "Premium", "Family"],
            n,
            p=[0.4, 0.4, 0.2]
        ),

        "preferred_category": preferred_categories,

        "country": countries,

        "state": [location[0] for location in locations],

        "city": [location[1] for location in locations],

        "signup_date": pd.to_datetime(
            np.random.choice(
                pd.date_range("2025-01-01", "2026-11-30"),
                n
            )
        )
    })

def generate_owners(n=100):
    return pd.DataFrame({
        "owner_id": [
            f"OWN{i:03d}" for i in range(1, n + 1)
        ],
        "owner_name": [
            f"Owner_{i}" for i in range(1, n + 1)
        ],
        "owner_country": np.random.choice(
            ["India", "USA", "UK", "Canada"],
            n
        )
    })



def generate_artworks(owners, n=500):

    categories = [
        "Nature",
        "Abstract",
        "Architecture",
        "Portrait",
        "Digital Art"
    ]

    category_rates = {
        "Nature": 1.15,
        "Abstract": 1.00,
        "Architecture": 0.95,
        "Portrait": 1.10,
        "Digital Art": 1.25
    }

    selected_categories = np.random.choice(
        categories,
        n
    )

    quality_scores = np.round(
        np.random.uniform(1, 10, n),
        2
    )

    popularity_factors = np.clip(
        np.random.lognormal(
            mean=0,
            sigma=0.30,
            size=n
        ),
        0.5,
        2.0
    )
    
    # Simulated engagement trend for each artwork
    engagement_trends = np.random.choice(
    ["Growing", "Stable", "Declining"],
    n,
    p=[0.35, 0.40, 0.25]
)

    return pd.DataFrame({
        "artwork_id": [
            f"ART{i:04d}" for i in range(1, n + 1)
        ],

        "owner_id": np.random.choice(
            owners["owner_id"],
            n
        ),

        "category": selected_categories,

        "upload_date": pd.to_datetime(
            np.random.choice(
                pd.date_range("2025-01-01", "2026-11-30"),
                n
            )
        ),

        "base_rate_per_minute": np.round(
            np.random.uniform(0.5, 5.0, n),
            2
        ),

        "quality_score": quality_scores,

        "popularity_factor": np.round(
            popularity_factors *
            np.array([
                category_rates[c]
                for c in selected_categories
            ]),
            
            3
        ),

        "engagement_trend": engagement_trends
        
    })

def generate_devices(subscribers, n=1500):
    # Select subscribers so device locations match subscriber locations
    subscriber_rows = subscribers.sample(
        n=n,
        replace=True
    )

    return pd.DataFrame({
        "device_id": [
            f"DEV{i:04d}" for i in range(1, n + 1)
        ],
        "subscriber_id": subscriber_rows[
            "subscriber_id"
        ].to_numpy(),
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
            ["Small", "Medium", "Large", "Extra Large"],
            n
        ),
        "country": subscriber_rows[
            "country"
        ].to_numpy(),
        "state": subscriber_rows[
            "state"
        ].to_numpy(),
        "city": subscriber_rows[
            "city"
        ].to_numpy()
    })



def generate_playbacks(subscribers, artworks, devices, n=20000):

    # --------------------------------------------------
    # 1. SELECT DEVICES AND SUBSCRIBERS
    # --------------------------------------------------

    device_rows = devices.sample(
        n=n,
        replace=True
    ).reset_index(drop=True)

    subscriber_lookup = subscribers.set_index(
        "subscriber_id"
    )

    subscriber_rows = subscriber_lookup.loc[
        device_rows["subscriber_id"]
    ].reset_index(drop=True)

    # --------------------------------------------------
    # 2. MATCH SUBSCRIBER PREFERENCES WITH ARTWORKS
    # --------------------------------------------------

    artwork_lookup = artworks.reset_index(drop=True).copy()

    artwork_lookup["upload_date"] = pd.to_datetime(
        artwork_lookup["upload_date"]
    )

    category_bonus = {
        "Nature": 1.15,
        "Abstract": 1.00,
        "Architecture": 0.95,
        "Portrait": 1.10,
        "Digital Art": 1.25
    }

    category_factors = artwork_lookup["category"].map(
        category_bonus
    ).to_numpy()

    quality_factors = (
        artwork_lookup["quality_score"].to_numpy() / 5
    )

    appeal_factors = (
        artwork_lookup["popularity_factor"].to_numpy()
    )

    price_factors = (
        1 / np.sqrt(
            artwork_lookup["base_rate_per_minute"].to_numpy()
        )
    )

    # --------------------------------------------------
    # 3. GENERATE PLAYBACK DATES
    # --------------------------------------------------

    playback_dates = pd.to_datetime(
        np.random.choice(
            pd.date_range("2026-01-01", "2026-12-12"),
            n
        )
    )

    # --------------------------------------------------
    # 4. SELECT ARTWORKS BASED ON PREFERENCES
    # --------------------------------------------------

    artwork_indices = []

    artwork_categories = artwork_lookup[
        "category"
    ].to_numpy()

    for preferred_category in subscriber_rows[
        "preferred_category"
    ]:

        category_match = (
            artwork_categories == preferred_category
        )

        preference_factor = np.where(
            category_match,
            3.0,
            1.0
        )

        weights = (
            preference_factor
            * category_factors
            * quality_factors
            * appeal_factors
            * price_factors
        )

        weights = weights / weights.sum()

        selected_index = np.random.choice(
            len(artwork_lookup),
            p=weights
        )

        artwork_indices.append(selected_index)

    selected_artworks = artwork_lookup.iloc[
        artwork_indices
    ].reset_index(drop=True)

    # --------------------------------------------------
    # 5. GENERATE PLAYBACK DURATION
    # --------------------------------------------------

    base_duration = np.random.gamma(
        shape=2.5,
        scale=5,
        size=n
    )

    engagement_multiplier = (
        selected_artworks["quality_score"].to_numpy()
        / 5
    )

    duration = (
        base_duration * engagement_multiplier
    )

    duration = np.clip(
        duration,
        1,
        120
    )

    # --------------------------------------------------
    # 6. GENERATE PLAYBACK DATASET
    # --------------------------------------------------

    playback = pd.DataFrame({

        "playback_id": [
            f"PLY{i:06d}" for i in range(1, n + 1)
        ],

        "subscriber_id": device_rows[
            "subscriber_id"
        ].to_numpy(),

        "device_id": device_rows[
            "device_id"
        ].to_numpy(),

        "artwork_id": selected_artworks[
            "artwork_id"
        ].to_numpy(),

        "playback_date": playback_dates,

        "duration_minutes": np.round(
            duration,
            2
        ),

        "country": device_rows[
            "country"
        ].to_numpy(),

        "state": device_rows[
            "state"
        ].to_numpy(),

        "city": device_rows[
            "city"
        ].to_numpy()
    })

    return playback

def main():
    print("Generating synthetic ArtIntelligence data...")

    subscribers = generate_subscribers()
    owners = generate_owners()
    artworks = generate_artworks(owners)
    devices = generate_devices(subscribers)

    playbacks = generate_playbacks(
        subscribers,
        artworks,
        devices
    )

    datasets = {
        "subscribers": subscribers,
        "owners": owners,
        "artworks": artworks,
        "devices": devices,
        "playbacks": playbacks
    }

    for name, dataframe in datasets.items():
        dataframe.to_csv(
            OUTPUT_DIR / f"{name}.csv",
            index=False
        )
        print(
            f"{name}: {len(dataframe)} records generated"
        )

    print("\nSynthetic datasets generated successfully!")
    print(f"Saved in: {OUTPUT_DIR}")

    print("\nLocation columns added:")
    print("Country, State, City")


if __name__ == "__main__":
    main()
