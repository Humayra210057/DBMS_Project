import streamlit as st
import psycopg2
import pandas as pd

# ======================================
# DATABASE CONNECTION
# ======================================
@st.cache_resource
def get_connection():
    return psycopg2.connect(
        dbname="amr_surveillance",
        user="amr_admin",
        password="new_password",
        host="localhost",
        port="5432"
    )

conn = get_connection()

# ======================================
# PAGE CONFIG
# ======================================
st.set_page_config(
    page_title="AMR Surveillance Dashboard",
    layout="wide"
)

st.title("🦠 AMR Surveillance Dashboard (Bangladesh)")
st.markdown("Data Source: WHO-GLASS")

# ======================================
# LOAD FILTER OPTIONS
# ======================================
@st.cache_data
def load_filters():
    query = """
    SELECT DISTINCT scientific_name FROM organisms ORDER BY scientific_name
    """
    orgs = pd.read_sql(query, conn)

    query2 = """
    SELECT DISTINCT name FROM antibiotics ORDER BY name
    """
    abx = pd.read_sql(query2, conn)

    return orgs["scientific_name"].tolist(), abx["name"].tolist()

organisms, antibiotics = load_filters()

# ======================================
# SIDEBAR FILTERS
# ======================================
st.sidebar.header("Filters")

selected_org = st.sidebar.selectbox("Organism", organisms)
selected_abx = st.sidebar.selectbox("Antibiotic Class", antibiotics)

specimen = st.sidebar.selectbox("Specimen Type", ["All", "Blood", "Urine"])

# ======================================
# QUERY FUNCTION
# ======================================
def get_data(org, abx, specimen):
    query = f"""
    SELECT 
        s.year,
        s.specimen_type,
        s.resistance_rate_percent
    FROM surveillance_data s
    JOIN organisms o ON s.organism_id = o.organism_id
    JOIN antibiotics a ON s.antibiotic_id = a.antibiotic_id
    WHERE o.scientific_name = %s
    AND a.name = %s
    """

    params = [org, abx]

    if specimen != "All":
        query += " AND s.specimen_type = %s"
        params.append(specimen)

    query += " ORDER BY s.year"

    return pd.read_sql(query, conn, params=params)

# ======================================
# LOAD DATA
# ======================================
df = get_data(selected_org, selected_abx, specimen)

# ======================================
# DISPLAY
# ======================================
st.subheader("📊 Resistance Trend")

if df.empty:
    st.warning("No data available for selected filters")
else:
    st.line_chart(
        df.groupby("year")["resistance_rate_percent"].mean()
    )

# ======================================
# BREAKDOWN BY SPECIMEN
# ======================================
st.subheader("🧪 Specimen Comparison")

if not df.empty:
    pivot = df.pivot_table(
        index="year",
        columns="specimen_type",
        values="resistance_rate_percent",
        aggfunc="mean"
    )
    st.line_chart(pivot)

# ======================================
# TABLE VIEW
# ======================================
st.subheader("📄 Raw Data")

st.dataframe(df)

# ======================================
# KPI METRICS
# ======================================
st.subheader("📌 Key Insights")

if not df.empty:
    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Average Resistance",
        f"{df['resistance_rate_percent'].mean():.2f}%"
    )

    col2.metric(
        "Max Resistance",
        f"{df['resistance_rate_percent'].max():.2f}%"
    )

    col3.metric(
        "Records",
        len(df)
    )

# ======================================
# TOP RESISTANCE QUERY
# ======================================
st.subheader("🔥 Highest Resistance Combinations")

query_top = """
SELECT 
    o.scientific_name,
    a.name,
    AVG(s.resistance_rate_percent) as avg_resistance
FROM surveillance_data s
JOIN organisms o ON s.organism_id=o.organism_id
JOIN antibiotics a ON s.antibiotic_id=a.antibiotic_id
GROUP BY o.scientific_name, a.name
ORDER BY avg_resistance DESC
LIMIT 10
"""

top_df = pd.read_sql(query_top, conn)

st.dataframe(top_df)

# ======================================
# FOOTER
# ======================================
st.markdown("---")
st.markdown("Built with Streamlit | AMR Surveillance Project")