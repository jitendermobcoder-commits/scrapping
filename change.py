import os
import pandas as pd
from sqlalchemy import create_engine, text

# ========== CONFIG ==========
SQLHOST = "35.224.49.94"
SQLPORT = "5432"
SQLUSER = "postgres"
SQLPASSWORD = "[k&qEAGM+9Px<-7#"
SQLDB = "stagingdb"

CSV_FILE = "/Users/mobcoderid-225/Desktop/scrapping/nam_full_papers.csv"  # 👈 Path to your CSV
TABLE_NAME = "papers"

# ========== DATABASE CONNECTION ==========
DB_URI = f"postgresql+psycopg2://{SQLUSER}:{SQLPASSWORD}@{SQLHOST}:{SQLPORT}/{SQLDB}"
engine = create_engine(DB_URI)

# ========== LOAD CSV ==========
if not os.path.exists(CSV_FILE):
    raise FileNotFoundError(f"CSV not found: {CSV_FILE}")

df = pd.read_csv(CSV_FILE)

# Basic validation
if "paper_id" not in df.columns or "full_text" not in df.columns:
    raise ValueError("CSV must contain 'paper_id' and 'full_text' columns")

print(f"📄 Loaded {len(df)} rows from CSV")

# ========== UPDATE DATABASE ==========
updated_count = 0
not_found = 0

with engine.begin() as conn:
    for _, row in df.iterrows():
        paper_id = str(row["paper_id"]).strip()  # ✅ always string
        full_text = str(row["full_text"]).strip()

        print(f"🔄 Updating paper_id={paper_id} | text length={len(full_text)}")

        result = conn.execute(
            text(f"""
                UPDATE {TABLE_NAME}
                SET full_text = :full_text
                WHERE paper_id = :paper_id
            """),
            {"full_text": full_text, "paper_id": paper_id}
        )

        if result.rowcount > 0:
            print(f"✅ Updated paper_id={paper_id}")
            updated_count += 1
        else:
            print(f"⚠️ No match found for paper_id={paper_id}")
            not_found += 1

print(f"\n🎉 Done! {updated_count} rows updated, {not_found} not found.")
