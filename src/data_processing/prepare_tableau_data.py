import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REPORTS_DIR = ROOT / "reports"
HYBRID_DIR = ROOT / "data" / "hybrid"
PROCESSED_DIR = ROOT / "data" / "processed"
TABLEAU_DIR = ROOT / "data" / "tableau"


def copy_csv_files(source_dir, destination_dir):

    if not source_dir.exists():
        print(f"WARNING: Folder not found: {source_dir}")
        return

    destination_dir.mkdir(parents=True, exist_ok=True)

    files = list(source_dir.glob("*.csv"))

    for file in files:
        shutil.copy2(
            file,
            destination_dir / file.name
        )

    print(f"{destination_dir.name}: {len(files)} CSV files copied")


def main():

    print("\nARTINTELLIGENCE TABLEAU DATA PREPARATION")
    print("=" * 60)

    TABLEAU_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Original hybrid platform datasets
    copy_csv_files(
        HYBRID_DIR,
        TABLEAU_DIR / "Source_Data"
    )

    # 2. Revenue intelligence
    copy_csv_files(
        REPORTS_DIR / "revenue",
        TABLEAU_DIR / "Revenue"
    )

    # 3. Subscriber intelligence
    copy_csv_files(
        REPORTS_DIR / "subscriber_intelligence",
        TABLEAU_DIR / "Subscribers"
    )

    # 4. Artwork owner intelligence
    copy_csv_files(
        REPORTS_DIR / "artwork_owner_intelligence",
        TABLEAU_DIR / "Artwork_Owners"
    )

    # 5. Platform administrator intelligence
    copy_csv_files(
        REPORTS_DIR / "platform_admin_intelligence",
        TABLEAU_DIR / "Platform_Admin"
    )

    # 6. Machine learning outputs
    ml_folder = TABLEAU_DIR / "Machine_Learning"
    ml_folder.mkdir(parents=True, exist_ok=True)

    copy_csv_files(
        REPORTS_DIR / "ml",
        ml_folder
    )

    oof_file = (
        PROCESSED_DIR /
        "artwork_popularity_oof_predictions.csv"
    )

    if oof_file.exists():
        shutil.copy2(
            oof_file,
            ml_folder / oof_file.name
        )
        print("OOF artwork ranking: copied")
    else:
        print("WARNING: OOF ranking file not found")

    print("\nTABLEAU DATA PREPARATION COMPLETED")
    print("=" * 60)

    print(f"\nOutput directory: {TABLEAU_DIR}")

    total_files = sum(
        1 for file in TABLEAU_DIR.rglob("*.csv")
    )

    print(f"Total CSV datasets prepared: {total_files}")


if __name__ == "__main__":
    main()