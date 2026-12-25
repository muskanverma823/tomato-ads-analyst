
from pathlib import Path
import pandas as pd
import statsmodels.formula.api as smf

BASE = Path(__file__).resolve().parents[1]

INPUT_PATH = BASE / "data" / "processed" / "city_week_panel.csv"
OUTPUT_PATH = BASE / "data" / "processed" / "event_study_results.csv"

df = pd.read_csv(INPUT_PATH)
df["week_start"] = pd.to_datetime(df["week_start"])

rollout_date = pd.Timestamp("2026-06-01")

df["event_time"] = (
    (df["week_start"] - rollout_date).dt.days // 7
).astype(int)

# Create treatment interaction for every event week,
# excluding -1 as the reference week.
event_columns = []

for k in sorted(df["event_time"].unique()):
    if k == -1:
        continue

    col = f"event_{'m' + str(abs(k)) if k < 0 else 'p' + str(k)}"

    df[col] = (
        (df["event_time"] == k).astype(int)
        * df["treatment_group"]
    )

    event_columns.append(col)

formula = (
    "gmv_inr ~ C(city) + C(week_start) + "
    + " + ".join(event_columns)
)

model = smf.ols(formula, data=df).fit(cov_type="HC1")

print("=" * 60)
print("CORRECTED EVENT STUDY ANALYSIS")
print("=" * 60)

print("\nReference week: May 25, 2026 (event time -1)")
print("\nWeekly effects relative to reference week:")

results = []

for k in sorted(df["event_time"].unique()):
    if k == -1:
        continue

    col = f"event_{'m' + str(abs(k)) if k < 0 else 'p' + str(k)}"

    ci_low, ci_high = model.conf_int().loc[col]

    results.append({
        "event_time": k,
        "effect_inr": model.params[col],
        "ci_lower": ci_low,
        "ci_upper": ci_high,
        "p_value": model.pvalues[col]
    })

result_df = pd.DataFrame(results)

print(result_df.to_string(index=False))

result_df.to_csv(OUTPUT_PATH, index=False)

print("\nModel rank:", model.model.rank)
print("Number of model columns:", model.model.exog.shape[1])

# Joint test of all pre-treatment coefficients
pre_terms = [
    "event_m8",
    "event_m7",
    "event_m6",
    "event_m5",
    "event_m4",
    "event_m3",
    "event_m2"
]

restriction = ", ".join(f"{term} = 0" for term in pre_terms)

joint_test = model.f_test(restriction)

print("\nJoint Pre-Trend Test")
print("F-statistic:", float(joint_test.fvalue))
print("P-value:", float(joint_test.pvalue))

print("\nResults saved to:", OUTPUT_PATH)
print("\nCorrected event study completed!")
