
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"

FILES = [
    "orders.csv",
    "ad_clicks.csv",
    "ad_impressions.csv",
    "campaigns.csv",
    "restaurants.csv",
    "sessions.csv",
    "calendar.csv",
]

def main():
    print("\n========== TOMATO ADS DATA AUDIT ==========\n")

    tables = {}

    for filename in FILES:
        path = RAW / filename

        if not path.exists():
            raise FileNotFoundError(f"Missing file: {path}")

        df = pd.read_csv(path)
        tables[filename] = df

        print(f"\n--- {filename} ---")
        print("Rows:", f"{len(df):,}")
        print("Columns:", len(df.columns))
        print("Missing values:")
        print(df.isnull().sum()[df.isnull().sum() > 0])
        print("Duplicate full rows:", df.duplicated().sum())

    # Primary key checks
    print("\n========== PRIMARY KEY CHECKS ==========")

    keys = {
        "orders.csv": "order_id",
        "ad_clicks.csv": "click_id",
        "campaigns.csv": "campaign_id",
        "restaurants.csv": "restaurant_id",
    }

    for filename, key in keys.items():
        df = tables[filename]
        print(
            filename,
            "| duplicate keys:",
            df[key].duplicated().sum(),
            "| unique keys:",
            df[key].nunique()
        )

    # Order duplicate investigation
    print("\n========== ORDER DUPLICATES ==========")

    orders = tables["orders.csv"]
    duplicate_orders = orders[
        orders["order_id"].duplicated(keep=False)
    ]

    print("Duplicate order IDs:",
          duplicate_orders["order_id"].nunique())

    varying_columns = [
        c for c in orders.columns if c != "order_id"
    ]

    conflicting = (
        duplicate_orders.groupby("order_id")[varying_columns]
        .nunique(dropna=False)
        .gt(1)
        .any(axis=1)
    )

    print("Identical duplicate groups:", (~conflicting).sum())
    print("Conflicting duplicate groups:", conflicting.sum())

    print("\nConflicting order records:")
    print(
        duplicate_orders[
            duplicate_orders["order_id"].isin(
                conflicting[conflicting].index
            )
        ].to_string(index=False)
    )

    # Foreign key checks
    print("\n========== RELATIONSHIP CHECKS ==========")

    restaurants = tables["restaurants.csv"]
    campaigns = tables["campaigns.csv"]

    relationships = [
        ("orders", orders, "restaurant_id", restaurants),
        ("campaigns", campaigns, "restaurant_id", restaurants),
        ("clicks", tables["ad_clicks.csv"],
         "restaurant_id", restaurants),
        ("clicks", tables["ad_clicks.csv"],
         "campaign_id", campaigns),
        ("impressions", tables["ad_impressions.csv"],
         "campaign_id", campaigns),
    ]

    for name, child, key, parent in relationships:
        parent_key = key
        missing = ~child[key].isin(parent[parent_key])

        print(
            f"{name} -> {key}:",
            int(missing.sum()),
            "orphan rows"
        )

    print("\n========== AUDIT COMPLETED ==========")


if __name__ == "__main__":
    main()
