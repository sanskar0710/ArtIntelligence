
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "hybrid"


# --------------------------------------------------
# LOAD DATASETS
# --------------------------------------------------

def load_datasets():

    required_files = [
        "owners.csv",
        "artworks.csv",
        "subscribers.csv",
        "subscriptions.csv",
        "devices.csv",
        "playbacks.csv"
    ]

    datasets = {}

    for filename in required_files:

        filepath = DATA_DIR / filename

        if not filepath.exists():
            raise FileNotFoundError(
                f"Missing dataset: {filepath}"
            )

        datasets[filename.replace(".csv", "")] = (
            pd.read_csv(filepath)
        )

    return datasets


# --------------------------------------------------
# VALIDATION HELPERS
# --------------------------------------------------

def check_primary_key(df, column, dataset_name):

    if column not in df.columns:
        print(f"FAIL: {dataset_name} missing {column}")
        return False

    duplicates = df[column].duplicated().sum()
    missing = df[column].isna().sum()

    passed = duplicates == 0 and missing == 0

    print(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{dataset_name}.{column}: "
        f"{duplicates} duplicates, {missing} missing"
    )

    return passed


def check_foreign_key(
    child_df,
    child_column,
    parent_df,
    parent_column,
    relationship
):

    if child_column not in child_df.columns:
        print(f"FAIL: Missing column {child_column}")
        return False

    if parent_column not in parent_df.columns:
        print(f"FAIL: Missing column {parent_column}")
        return False

    invalid = (
        ~child_df[child_column].isin(
            parent_df[parent_column]
        )
    ).sum()

    passed = invalid == 0

    print(
        f"{'PASS' if passed else 'FAIL'}: "
        f"{relationship}: {invalid} invalid references"
    )

    return passed


def check_required_columns(df, columns, dataset_name):

    missing_columns = [
        column for column in columns
        if column not in df.columns
    ]

    if missing_columns:

        print(
            f"FAIL: {dataset_name} missing columns: "
            f"{missing_columns}"
        )

        return False

    print(f"PASS: {dataset_name} contains required columns")

    return True


# --------------------------------------------------
# MAIN VALIDATION
# --------------------------------------------------

def validate_datasets():

    print("\nARTINTELLIGENCE HYBRID DATA VALIDATION")
    print("=" * 55)

    data = load_datasets()

    owners = data["owners"]
    artworks = data["artworks"]
    subscribers = data["subscribers"]
    subscriptions = data["subscriptions"]
    devices = data["devices"]
    playbacks = data["playbacks"]

    results = []

    # --------------------------------------------------
    # 1. RECORD COUNTS
    # --------------------------------------------------

    print("\n1. RECORD COUNT VALIDATION")
    print("-" * 40)

    expected_counts = {
        "owners": 100,
        "artworks": 63061,
        "subscribers": 1000,
        "subscriptions": 1000,
        "devices": 1500,
        "playbacks": 20000
    }

    for name, expected in expected_counts.items():

        actual = len(data[name])
        passed = actual == expected

        results.append(passed)

        print(
            f"{'PASS' if passed else 'FAIL'}: "
            f"{name}: {actual:,} / {expected:,}"
        )

    # --------------------------------------------------
    # 2. REQUIRED COLUMN VALIDATION
    # --------------------------------------------------

    print("\n2. REQUIRED COLUMN VALIDATION")
    print("-" * 40)

    required_columns = {

        "owners": [
            "owner_id",
            "owner_name",
            "owner_country"
        ],

        "artworks": [
            "artwork_id",
            "artwork_title",
            "artist_name",
            "platform_category",
            "owner_id"
        ],

        "subscribers": [
            "subscriber_id",
            "preferred_category",
            "subscription_type",
            "country"
        ],

        "subscriptions": [
            "subscription_id",
            "subscriber_id",
            "monthly_fee",
            "subscription_status"
        ],

        "devices": [
            "device_id",
            "subscriber_id",
            "device_type"
        ],

        "playbacks": [
            "playback_id",
            "subscriber_id",
            "device_id",
            "artwork_id",
            "playback_timestamp",
            "duration_minutes"
        ]
    }

    for name, columns in required_columns.items():

        results.append(
            check_required_columns(
                data[name],
                columns,
                name
            )
        )

    # Stop further checks if required columns are missing.
    if not all(results[-len(required_columns):]):

        print("\nVALIDATION STOPPED: Required columns are missing.")
        return False

    # --------------------------------------------------
    # 3. PRIMARY KEY VALIDATION
    # --------------------------------------------------

    print("\n3. PRIMARY KEY VALIDATION")
    print("-" * 40)

    primary_keys = [
        (owners, "owner_id", "owners"),
        (artworks, "artwork_id", "artworks"),
        (subscribers, "subscriber_id", "subscribers"),
        (subscriptions, "subscription_id", "subscriptions"),
        (devices, "device_id", "devices"),
        (playbacks, "playback_id", "playbacks")
    ]

    for df, column, name in primary_keys:

        results.append(
            check_primary_key(df, column, name)
        )

    # --------------------------------------------------
    # 4. FOREIGN KEY VALIDATION
    # --------------------------------------------------

    print("\n4. FOREIGN KEY VALIDATION")
    print("-" * 40)

    relationships = [

        (
            artworks,
            "owner_id",
            owners,
            "owner_id",
            "Artworks -> Owners"
        ),

        (
            subscriptions,
            "subscriber_id",
            subscribers,
            "subscriber_id",
            "Subscriptions -> Subscribers"
        ),

        (
            devices,
            "subscriber_id",
            subscribers,
            "subscriber_id",
            "Devices -> Subscribers"
        ),

        (
            playbacks,
            "subscriber_id",
            subscribers,
            "subscriber_id",
            "Playbacks -> Subscribers"
        ),

        (
            playbacks,
            "device_id",
            devices,
            "device_id",
            "Playbacks -> Devices"
        ),

        (
            playbacks,
            "artwork_id",
            artworks,
            "artwork_id",
            "Playbacks -> Artworks"
        )
    ]

    for child, child_col, parent, parent_col, label in relationships:

        results.append(
            check_foreign_key(
                child,
                child_col,
                parent,
                parent_col,
                label
            )
        )

    # --------------------------------------------------
    # 5. MISSING VALUE VALIDATION
    # --------------------------------------------------

    print("\n5. MISSING VALUE VALIDATION")
    print("-" * 40)

    important_columns = {

        "owners": [
            "owner_id",
            "owner_name"
        ],

        "artworks": [
            "artwork_id",
            "artwork_title",
            "artist_name",
            "owner_id",
            "platform_category"
        ],

        "subscribers": [
            "subscriber_id",
            "preferred_category",
            "country"
        ],

        "subscriptions": [
            "subscription_id",
            "subscriber_id",
            "monthly_fee"
        ],

        "devices": [
            "device_id",
            "subscriber_id",
            "device_type"
        ],

        "playbacks": [
            "playback_id",
            "subscriber_id",
            "device_id",
            "artwork_id",
            "playback_timestamp",
            "duration_minutes"
        ]
    }

    for name, columns in important_columns.items():

        for column in columns:

            missing = data[name][column].isna().sum()

            passed = missing == 0
            results.append(passed)

            print(
                f"{'PASS' if passed else 'FAIL'}: "
                f"{name}.{column}: {missing} missing"
            )

    # --------------------------------------------------
    # 6. BUSINESS RULE VALIDATION
    # --------------------------------------------------

    print("\n6. BUSINESS RULE VALIDATION")
    print("-" * 40)

    valid_categories = {
        "Portrait",
        "Nature & Landscape",
        "Architecture & Urban",
        "Abstract & Symbolic",
        "Historical & Religious",
        "Still Life & Objects",
        "Figurative & Genre",
        "Other"
    }

    category_errors = (
        ~artworks["platform_category"].isin(
            valid_categories
        )
    ).sum()

    results.append(category_errors == 0)

    print(
        f"{'PASS' if category_errors == 0 else 'FAIL'}: "
        f"Artwork categories: {category_errors} invalid"
    )

    valid_subscription_types = {
        "Basic",
        "Premium",
        "Family"
    }

    invalid_types = (
        ~subscribers["subscription_type"].isin(
            valid_subscription_types
        )
    ).sum()

    results.append(invalid_types == 0)

    print(
        f"{'PASS' if invalid_types == 0 else 'FAIL'}: "
        f"Subscription types: {invalid_types} invalid"
    )

    valid_fees = {
        "Basic": 199,
        "Premium": 399,
        "Family": 599
    }

    expected_fees = subscriptions[
        "subscription_type"
    ].map(valid_fees)

    fee_errors = (
        subscriptions["monthly_fee"] != expected_fees
    ).sum()

    results.append(fee_errors == 0)

    print(
        f"{'PASS' if fee_errors == 0 else 'FAIL'}: "
        f"Subscription fee consistency: {fee_errors} invalid"
    )

    valid_statuses = {
        "Active",
        "Cancelled",
        "Expired"
    }

    status_errors = (
        ~subscriptions["subscription_status"].isin(
            valid_statuses
        )
    ).sum()

    results.append(status_errors == 0)

    print(
        f"{'PASS' if status_errors == 0 else 'FAIL'}: "
        f"Subscription statuses: {status_errors} invalid"
    )

    invalid_durations = (
        (playbacks["duration_minutes"] <= 0)
        | (playbacks["duration_minutes"] > 120)
    ).sum()

    results.append(invalid_durations == 0)

    print(
        f"{'PASS' if invalid_durations == 0 else 'FAIL'}: "
        f"Playback durations: {invalid_durations} invalid"
    )

    # --------------------------------------------------
    # 7. DEVICE-SUBSCRIBER CONSISTENCY
    # --------------------------------------------------

    print("\n7. RELATIONSHIP CONSISTENCY")
    print("-" * 40)

    device_mapping = devices.set_index(
        "device_id"
    )["subscriber_id"]

    expected_subscribers = (
        playbacks["device_id"].map(device_mapping)
    )

    consistency_errors = (
        expected_subscribers != playbacks["subscriber_id"]
    ).sum()

    results.append(consistency_errors == 0)

    print(
        f"{'PASS' if consistency_errors == 0 else 'FAIL'}: "
        f"Playback device-subscriber consistency: "
        f"{consistency_errors} invalid"
    )

    # --------------------------------------------------
    # 8. FINAL REPORT
    # --------------------------------------------------

    print("\n" + "=" * 55)
    print("VALIDATION SUMMARY")
    print("=" * 55)

    passed = sum(results)
    total = len(results)

    print(f"Checks passed: {passed}/{total}")
    print(f"Checks failed: {total - passed}/{total}")

    if passed == total:

        print("\nALL DATA VALIDATION CHECKS PASSED!")

    else:

        print("\nVALIDATION ISSUES FOUND.")
        print("Review failed checks before proceeding.")

    return passed == total


# --------------------------------------------------
# EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    success = validate_datasets()

    if not success:
        raise SystemExit(1)
