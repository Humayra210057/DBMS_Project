import pandas as pd
import psycopg2
from pathlib import Path

# =====================================================
# DATABASE CONFIG
# =====================================================

DB_CONFIG = {
    "dbname": "amr_surveillance",
    "user": "amr_admin",
    "password": "new_password",
    "host": "localhost",
    "port": "5432"
}

CLEANED_DATA_DIR = Path("data/cleaned")


# =====================================================
# SAFE NORMALIZATION
# =====================================================

def normalize_specimen(value):
    if pd.isna(value):
        return "Blood"

    value = str(value).strip().lower()

    mapping = {
        "blood": "Blood",
        "blood specimen": "Blood",
        "urine": "Urine",
        "urine specimen": "Urine",
        "csf": "CSF",
        "serum": "Serum"
    }

    return mapping.get(value, "Blood")


def normalize_number(value):
    try:
        return float(value)
    except:
        return None


# =====================================================
# DB CONNECTION
# =====================================================

def connect_to_database():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✓ Database connection established")
        return conn
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        return None


# =====================================================
# LOOKUPS (unchanged)
# =====================================================

GRAM_MAP = {
    "Escherichia coli": "Gram-negative",
    "Klebsiella pneumoniae": "Gram-negative",
    "Pseudomonas aeruginosa": "Gram-negative",
    "Staphylococcus aureus": "Gram-positive"
}

PRIORITY_MAP = {
    "Escherichia coli": "Critical",
    "Klebsiella pneumoniae": "Critical",
    "Pseudomonas aeruginosa": "Critical",
    "Staphylococcus aureus": "High"
}

WHO_AWARE_MAP = {
    "Carbapenems": "Reserve",
    "Fluoroquinolones": "Watch",
    "Third-generation cephalosporins": "Watch",
    "Fourth-generation cephalosporins": "Watch",
    "Sulfonamides and trimethoprim": "Access",
    "Macrolides": "Watch",
    "Tetracyclines": "Access",
    "Nitroimidazoles": "Access",
    "Penicillins (beta-lactamase resistant)": "Access"
}


# =====================================================
# DIMENSIONS
# =====================================================

def get_or_create_organism(conn, name):
    cur = conn.cursor()

    cur.execute("""
        SELECT organism_id FROM organisms WHERE scientific_name=%s
    """, (name,))

    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute("""
        INSERT INTO organisms (scientific_name, gram_type, pathogen_priority)
        VALUES (%s,%s,%s)
        RETURNING organism_id
    """, (
        name,
        GRAM_MAP.get(name),
        PRIORITY_MAP.get(name)
    ))

    conn.commit()
    return cur.fetchone()[0]


def get_or_create_antibiotic(conn, name):
    cur = conn.cursor()

    cur.execute("""
        SELECT antibiotic_id FROM antibiotics WHERE name=%s
    """, (name,))

    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute("""
        INSERT INTO antibiotics (name, class, who_aware_category)
        VALUES (%s,%s,%s)
        RETURNING antibiotic_id
    """, (
        name,
        name,
        WHO_AWARE_MAP.get(name, "Watch")
    ))

    conn.commit()
    return cur.fetchone()[0]


def get_location_id(conn):
    cur = conn.cursor()

    cur.execute("""
        SELECT location_id FROM locations WHERE name='Bangladesh'
    """)

    row = cur.fetchone()
    if not row:
        raise ValueError("Bangladesh not found in locations table")

    return row[0]


# =====================================================
# LOAD DATA (FIXED)
# =====================================================

def load_data(conn, file_path):

    df = pd.read_csv(file_path)

    print(f"\nLoading {len(df)} records...")

    cur = conn.cursor()
    location_id = get_location_id(conn)

    loaded, errors = 0, 0

    for i, row in df.iterrows():

        try:
            organism = row.get("organism")
            antibiotic = row.get("antibiotic_class")

            if pd.isna(organism) or pd.isna(antibiotic):
                continue

            organism_id = get_or_create_organism(conn, organism)
            antibiotic_id = get_or_create_antibiotic(conn, antibiotic)

            specimen = normalize_specimen(row.get("specimen_type"))
            resistance = normalize_number(row.get("resistance_rate"))
            year = normalize_number(row.get("year"))

            if resistance is None or year is None:
                continue

            cur.execute("""
                INSERT INTO surveillance_data (
                    organism_id,
                    antibiotic_id,
                    location_id,
                    year,
                    specimen_type,
                    resistance_rate_percent,
                    sample_size,
                    data_source
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (
                    organism_id,
                    antibiotic_id,
                    location_id,
                    year,
                    specimen_type,
                    data_source
                )
                DO UPDATE SET
                    resistance_rate_percent = EXCLUDED.resistance_rate_percent
            """, (
                organism_id,
                antibiotic_id,
                location_id,
                int(year),
                specimen,
                resistance,
                None,
                "WHO-GLASS"
            ))

            loaded += 1

        except Exception as e:
            errors += 1
            conn.rollback()
            print(f"Row {i} failed: {e}")

    conn.commit()

    print("\n" + "=" * 50)
    print(f"Loaded: {loaded}")
    print(f"Errors: {errors}")
    print("=" * 50)


# =====================================================
# MAIN
# =====================================================

if __name__ == "__main__":

    print("Starting database load...")

    conn = connect_to_database()
    if not conn:
        raise SystemExit(1)

    file_path = CLEANED_DATA_DIR / "surveillance_data_cleaned.csv"

    if not file_path.exists():
        print("Cleaned file not found.")
        raise SystemExit(1)

    load_data(conn, file_path)

    conn.close()
    print("\n✓ Done")