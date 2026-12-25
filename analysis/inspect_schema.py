from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"

files = [
    "orders.csv",
    "ad_clicks.csv",
    "ad_impressions.csv",
    "campaigns.csv",
    "restaurants.csv",
    "sessions.csv",
    "calendar.csv"
]

for file in files:
    print("\n" + "=" * 60)
    print("FILE:", file)
    print("=" * 60)

    df = pd.read_csv(RAW / file, nrows=5)

    print("Columns:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nSample data:")
    print(df.head(2).to_string(index=False))