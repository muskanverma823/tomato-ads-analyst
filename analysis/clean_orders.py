
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "data" / "raw"
PROCESSED = BASE / "data" / "processed"

PROCESSED.mkdir(parents=True, exist_ok=True)


def clean_orders():

    print("\n========== ORDER CLEANING ==========\n")

    orders = pd.read_csv(RAW / "orders.csv")

    original_rows = len(orders)

    # 1. Validate primary key
    if orders["order_id"].isna().any():
        raise ValueError("Null order IDs found. Manual investigation required.")

    # 2. Remove exact duplicate records
    orders = orders.drop_duplicates().copy()

    exact_removed = original_rows - len(orders)

    # 3. Standardise city names
    city_mapping = {
    "Bangalore": "Bengaluru",
    "New Delhi": "Delhi",
    "Calcutta": "Kolkata",
    "Bombay": "Mumbai"
    }

    orders["city"] = orders["city"].replace(city_mapping)

    cleaned_records = []
    quarantined_records = []

    # 4. Resolve duplicate order IDs
    for order_id, group in orders.groupby("order_id", sort=False):

        if len(group) == 1:
            cleaned_records.append(group.iloc[0].to_dict())
            continue

        merged = {}
        conflict = False

        for column in orders.columns:

            values = group[column].dropna().unique()

            # Multiple different non-null values mean
            # the duplicate cannot safely be reconciled.
            if len(values) > 1:
                conflict = True
                break

            merged[column] = (
                values[0] if len(values) == 1 else None
            )

        if conflict:
            quarantined_records.extend(
                group.to_dict("records")
            )
        else:
            cleaned_records.append(merged)

    clean_df = pd.DataFrame(
        cleaned_records,
        columns=orders.columns
    )

    quarantine_df = pd.DataFrame(
        quarantined_records,
        columns=orders.columns
    )

    # 5. Validate output
    assert clean_df["order_id"].is_unique, \
        "Duplicate order IDs remain!"

    assert clean_df["order_id"].notna().all(), \
        "Null order IDs found!"

    # 5.1 Validate city standardisation
    expected_cities = {
    "Ahmedabad",
    "Bengaluru",
    "Chennai",
    "Delhi",
    "Hyderabad",
    "Jaipur",
    "Kolkata",
    "Mumbai",
    "Pune"
    }

    actual_cities = set(clean_df["city"].unique())

    assert actual_cities == expected_cities, (
        f"Unexpected cities: {actual_cities}"
    )

    print("City standardisation: PASSED")
    print("Total cities:", len(actual_cities))

    # 6. Save processed datasets
    clean_df.to_csv(
        PROCESSED / "orders_clean.csv",
        index=False
    )

    quarantine_df.to_csv(
        PROCESSED / "orders_quarantine.csv",
        index=False
    )

    # 7. Print audit summary
    print("Original rows:", original_rows)
    print("Exact duplicate rows removed:", exact_removed)
    print("Cleaned rows:", len(clean_df))
    print("Quarantined rows:", len(quarantine_df))
    print("Unique order IDs:", clean_df["order_id"].nunique())
    print(
        "Missing customer IDs after cleaning:",
        clean_df["customer_id"].isna().sum()
    )

    print("\nCity distribution:")
    print(clean_df["city"].value_counts())

    print("\nCleaning completed successfully!")


if __name__ == "__main__":
    clean_orders()
