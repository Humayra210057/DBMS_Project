import pandas as pd
from pathlib import Path
from io import StringIO

# ======================================================
# PATHS
# ======================================================
RAW_DATA_DIR = Path("data/raw")
CLEANED_DATA_DIR = Path("data/cleaned")
CLEANED_DATA_DIR.mkdir(parents=True, exist_ok=True)


# ======================================================
# TARGET FILTERS
# ======================================================

TARGET_ORGANISMS = [
    "Escherichia coli",
    "Klebsiella pneumoniae",
    "Staphylococcus aureus",
    "Pseudomonas aeruginosa"
]

# Standardized antibiotic classes ONLY
TARGET_CLASSES = [
    "Carbapenems",
    "Fluoroquinolones",
    "Third-generation cephalosporins",
    "Fourth-generation cephalosporins",
    "Sulfonamides and trimethoprim",
    "Macrolides",
    "Tetracyclines",
    "Nitroimidazoles",
    "Penicillins (beta-lactamase resistant)"
]

TARGET_SPECIMENS = ["blood", "urine"]


# ======================================================
# ANTIBIOTIC NORMALIZATION
# ======================================================

def normalize_antibiotic(value):
    """
    Convert mixed drug names / resistance labels
    into standardized antibiotic classes only.
    Unknown values return None and get dropped.
    """

    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    mapping = {

        # ---------------------------
        # CARBAPENEMS
        # ---------------------------
        "meropenem": "Carbapenems",
        "imipenem": "Carbapenems",
        "ertapenem": "Carbapenems",
        "doripenem": "Carbapenems",
        "carbapenem": "Carbapenems",
        "carbapenems": "Carbapenems",
        "carbapenem resistance": "Carbapenems",

        # ---------------------------
        # FLUOROQUINOLONES
        # ---------------------------
        "ciprofloxacin": "Fluoroquinolones",
        "levofloxacin": "Fluoroquinolones",
        "moxifloxacin": "Fluoroquinolones",
        "fluoroquinolones": "Fluoroquinolones",
        "fluoroquinolone resistance": "Fluoroquinolones",

        # ---------------------------
        # 3RD GEN CEPHALOSPORINS
        # ---------------------------
        "ceftriaxone": "Third-generation cephalosporins",
        "cefotaxime": "Third-generation cephalosporins",
        "ceftazidime": "Third-generation cephalosporins",
        "third-generation cephalosporins":
            "Third-generation cephalosporins",
        "third-generation cephalosporin resistance":
            "Third-generation cephalosporins",

        # ---------------------------
        # 4TH GEN CEPHALOSPORINS
        # ---------------------------
        "cefepime": "Fourth-generation cephalosporins",
        "fourth-generation cephalosporins":
            "Fourth-generation cephalosporins",

        # ---------------------------
        # OTHER
        # ---------------------------
        "sulfonamides and trimethoprim":
            "Sulfonamides and trimethoprim",

        "sulfonamides and trimethoprim resistance":
            "Sulfonamides and trimethoprim",

        "macrolides": "Macrolides",
        "tetracyclines": "Tetracyclines",
        "nitroimidazoles": "Nitroimidazoles",

        "penicillins (beta-lactamase resistant)":
            "Penicillins (beta-lactamase resistant)"
    }

    # Direct mapping
    if value in mapping:
        return mapping[value]

    # -----------------------------------
    # fallback pattern handling
    # catches label variants
    # -----------------------------------

    if "carbapenem" in value:
        return "Carbapenems"

    if (
        "ciprofloxacin" in value
        or "fluoroquinolone" in value
        or "levofloxacin" in value
    ):
        return "Fluoroquinolones"

    if (
        "ceftriaxone" in value
        or "cefotaxime" in value
        or "ceftazidime" in value
        or "third-generation ceph" in value
    ):
        return "Third-generation cephalosporins"

    if (
        "cefepime" in value
        or "fourth-generation ceph" in value
    ):
        return "Fourth-generation cephalosporins"

    return None


# ======================================================
# CLEAN SINGLE FILE
# ======================================================

def clean_surveillance_data(file_path):

    print(f"\nProcessing: {file_path.name}")

    try:

        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as f:
            lines = f.readlines()

        # --------------------------------
        # Find real table header
        # --------------------------------
        start_idx = None

        for i, line in enumerate(lines):
            if "Iso3" in line and "Year" in line:
                start_idx = i
                break

        if start_idx is None:
            print("  ⚠ No valid resistance table found -> skipping")
            return None

        data_lines = lines[start_idx:]

        df = pd.read_csv(
            StringIO("".join(data_lines))
        )

        print("  Columns found:", list(df.columns))

        # --------------------------------
        # Rename columns
        # --------------------------------

        df.rename(
            columns={
                "Year": "year",
                "PathogenName": "organism",
                "AntibioticGroup": "antibiotic_class",
                "PercentResistant": "resistance_rate",
                "Specimen": "specimen_type"
            },
            inplace=True
        )

        required_cols = [
            "year",
            "organism",
            "antibiotic_class",
            "resistance_rate"
        ]

        for col in required_cols:
            if col not in df.columns:
                print(
                    f"  ⚠ Missing column {col} -> skipping file"
                )
                return None

        # =================================
        # CRITICAL FIX:
        # Normalize antibiotic classes
        # =================================

        df["antibiotic_class"] = (
            df["antibiotic_class"]
            .apply(normalize_antibiotic)
        )

        df = df.dropna(
            subset=["antibiotic_class"]
        )

        df = df[
            df["antibiotic_class"]
            .isin(TARGET_CLASSES)
        ]

        # --------------------------------
        # Filter organisms
        # --------------------------------

        df = df[
            df["organism"].isin(
                TARGET_ORGANISMS
            )
        ]

        # --------------------------------
        # Filter specimen
        # --------------------------------

        if "specimen_type" in df.columns:

            df["specimen_type"] = (
                df["specimen_type"]
                .astype(str)
                .str.lower()
                .str.strip()
            )

            df = df[
                df["specimen_type"]
                .isin(TARGET_SPECIMENS)
            ]

        # --------------------------------
        # Clean numerics
        # --------------------------------

        df["resistance_rate"] = pd.to_numeric(
            df["resistance_rate"],
            errors="coerce"
        )

        df["year"] = pd.to_numeric(
            df["year"],
            errors="coerce"
        )

        # Add metadata
        df["data_source"] = "WHO-GLASS"

        # Drop bad rows
        df.dropna(
            subset=[
                "year",
                "organism",
                "resistance_rate"
            ],
            inplace=True
        )

        print(
            f"  ✓ Cleaned rows: {len(df)}"
        )

        return df

    except Exception as e:

        print(
            f"  ✗ Error processing file: {e}"
        )

        return None


# ======================================================
# MERGE ALL FILES
# ======================================================

def merge_all_data():

    all_data = []

    csv_files = list(
        RAW_DATA_DIR.glob("*.csv")
    )

    if not csv_files:
        print(
            "❌ No CSV files found in data/raw"
        )
        return None

    for file in csv_files:

        # skip non-resistance datasets
        if any(
            x in file.name.lower()
            for x in [
                "plot",
                "frequency",
                "sdg",
                "amc",
                "amu"
            ]
        ):
            print(
                f"Skipping non-resistance file: {file.name}"
            )
            continue

        df = clean_surveillance_data(file)

        if df is not None and not df.empty:
            all_data.append(df)

    if not all_data:
        print(
            "\n❌ No usable resistance data found"
        )
        return None

    merged = pd.concat(
        all_data,
        ignore_index=True
    )

    # remove duplicates
    merged.drop_duplicates(
        inplace=True
    )

    # sort
    merged = merged.sort_values(
        by=["year","organism","antibiotic_class"]
    )

    # -------------------------
    # schema validation
    # -------------------------

    print("\nNormalized antibiotic classes:")
    print(
        merged["antibiotic_class"]
        .value_counts()
        .sort_index()
    )

    output_path = (
        CLEANED_DATA_DIR /
        "surveillance_data_cleaned.csv"
    )

    merged.to_csv(
        output_path,
        index=False
    )

    print("\n" + "="*60)
    print(
        f"✅ CLEANED DATA SAVED: {output_path}"
    )
    print(
        f"Total records: {len(merged)}"
    )
    print(
        f"Years: {sorted(merged['year'].unique())}"
    )
    print(
        f"Organisms: {merged['organism'].unique()}"
    )
    print(
        "Antibiotic classes:"
    )
    print(
        merged["antibiotic_class"].unique()
    )
    print("="*60)

    return merged


# ======================================================
# RUN
# ======================================================

if __name__ == "__main__":

    print(
        "Starting data cleaning..."
    )

    result = merge_all_data()

    if result is not None:
        print(
            "\n🎉 Data cleaning completed successfully!"
        )
    else:
        print(
            "\n❌ Cleaning failed — check input files"
        )