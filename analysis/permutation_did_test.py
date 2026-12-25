
from pathlib import Path
from itertools import combinations

import pandas as pd
import statsmodels.formula.api as smf

BASE = Path(__file__).resolve().parents[1]
INPUT_PATH = BASE / "data" / "processed" / "city_week_panel.csv"
OUTPUT_PATH = BASE / "data" / "processed" / "permutation_results.csv"

df = pd.read_csv(INPUT_PATH)
df["week_start"] = pd.to_datetime(df["week_start"])

# Actual treatment cities
actual_treated = set(
    df.loc[df["treatment_group"] == 1, "city"].unique()
)

cities = sorted(df["city"].unique())
all_placebo_effects = []

# Calculate actual DiD effect
df["did"] = df["treatment_group"] * df["post_period"]

actual_model = smf.ols(
    "gmv_inr ~ did + C(city) + C(week_start)",
    data=df
).fit()

actual_effect = actual_model.params["did"]

print("=" * 60)
print("CITY-LEVEL PERMUTATION TEST")
print("=" * 60)

print("\nActual treatment cities:")
print(sorted(actual_treated))

print(f"\nObserved DiD effect: Rs. {actual_effect:,.2f}")

# Test every possible combination of 4 cities
for treated_combo in combinations(cities, 4):

    treated_set = set(treated_combo)

    placebo_df = df.copy()

    placebo_df["placebo_treatment"] = (
        placebo_df["city"].isin(treated_set).astype(int)
    )

    placebo_df["placebo_did"] = (
        placebo_df["placebo_treatment"]
        * placebo_df["post_period"]
    )

    model = smf.ols(
        "gmv_inr ~ placebo_did + C(city) + C(week_start)",
        data=placebo_df
    ).fit()

    placebo_effect = model.params["placebo_did"]

    all_placebo_effects.append({
        "treated_cities": ", ".join(sorted(treated_set)),
        "placebo_effect": placebo_effect
    })

results = pd.DataFrame(all_placebo_effects)

# Exact two-sided permutation p-value
extreme_count = (
    results["placebo_effect"].abs() >= abs(actual_effect)
).sum()

permutation_p = extreme_count / len(results)

results.to_csv(OUTPUT_PATH, index=False)

print("\nTotal possible assignments:", len(results))
print("Assignments as extreme as actual effect:", extreme_count)

print(f"\nExact permutation p-value: {permutation_p:.4f}")

print("\nPlacebo effect distribution:")
print(results["placebo_effect"].describe())

print("\nTop 10 largest absolute placebo effects:")
print(
    results.assign(
        abs_effect=results["placebo_effect"].abs()
    )
    .sort_values("abs_effect", ascending=False)
    .head(10)
    .to_string(index=False)
)

print("\nResults saved to:", OUTPUT_PATH)
print("\nPermutation test completed!")
