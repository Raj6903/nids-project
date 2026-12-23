from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent.parent / "data" / "cicids"

files = sorted(DATA.glob("*.csv"))
if not files:
    raise SystemExit(f"No CSV files found in {DATA}")

for f in files:
    # Column names in this dataset have stray spaces, so we strip them
    df = pd.read_csv(f, encoding="latin-1",
                     usecols=lambda c: c.strip() == "Label")
    df.columns = ["Label"]
    print(f"\n{f.name}")
    print(df["Label"].value_counts().to_string())