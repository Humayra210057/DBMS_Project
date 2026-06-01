print("SCRIPT IS RUNNING")
"""
Script 1: Data Verification & Organization
Purpose: Verify manually downloaded WHO GLASS data and organize files
Author: Humayra
Date: 2026-04-27
"""

import pandas as pd
from pathlib import Path

# Configuration
RAW_DATA_DIR = Path('data/raw')
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

# Your selected organisms and antibiotics
TARGET_ORGANISMS = [
    "Escherichia coli",
    "Klebsiella pneumoniae",
    "Staphylococcus aureus",
    "Pseudomonas aeruginosa"
]

TARGET_ANTIBIOTICS = [
    "Cefixime",
    "Azithromycin",
    "Doxycycline",
    "Cefuroxime",
    "Flucloxacillin",
    "Metronidazole"
]

def verify_downloaded_files():
    """
    Check if CSV files exist and preview structure
    """
    print("=" * 60)
    print("VERIFYING DOWNLOADED FILES")
    print("=" * 60)

    csv_files = list(RAW_DATA_DIR.glob('*.csv'))

    if not csv_files:
        print("\n❌ No CSV files found in data/raw/")
        print("→ Move your downloaded files into data/raw/")
        return []

    print(f"\nFound {len(csv_files)} CSV files:\n")

    for f in csv_files:
        print(f"✓ {f.name}")

    return csv_files


def preview_file_structure(csv_files):
    """
    Show column names and sample data
    """
    print("\n" + "=" * 60)
    print("PREVIEWING FILE STRUCTURE")
    print("=" * 60)

    for file in csv_files[:3]:  # preview first 3 files only
        print(f"\n📄 File: {file.name}")

        try:
            df = pd.read_csv(file)

            print("\nColumns:")
            print(list(df.columns))

            print("\nFirst 3 rows:")
            print(df.head(3))

        except Exception as e:
            print(f"❌ Error reading file: {e}")


def standardize_filenames(csv_files):
    """
    Rename files to clean, consistent format
    """
    print("\n" + "=" * 60)
    print("STANDARDIZING FILE NAMES")
    print("=" * 60)

    for file in csv_files:
        new_name = file.name.lower() \
            .replace(" ", "_") \
            .replace("(", "") \
            .replace(")", "") \
            .replace("-", "_")

        new_path = file.parent / new_name

        if file != new_path:
            file.rename(new_path)
            print(f"Renamed: {file.name} → {new_name}")

    print("\n✓ File renaming complete")


if __name__ == "__main__":
    print("Starting data verification...\n")

    # Step 1: Check files
    files = verify_downloaded_files()

    if files:
        # Step 2: Preview structure
        preview_file_structure(files)

        # Step 3: Clean file names
        standardize_filenames(files)

    print("\n✓ Data verification complete!")