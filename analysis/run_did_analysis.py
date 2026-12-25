
from pathlib import Path
import pandas as pd
import statsmodels.formula.api as smf

BASE = Path(__file__).resolve().parents[1]
INPUT_PATH = BASE / "data" / "processed" / "city_week_panel.csv"

df = pd.read_csv(INPUT_PATH)

df["week_start"] = pd.to_datetime(df["week_start"])

# Create treatment interaction
df["did"] = df["treatment_group"] * df["post_period"]

print("=" * 60)
print("DIFFERENCE-IN-DIFFERENCES ANALYSIS")
print("=" * 60)

# 1. Calculate average GMV before and after rollout
summary = (
    df.groupby(["treatment_group", "post_period"])["gmv_inr"]
    .mean()
    .reset_index()
)

print("\n1. Average weekly GMV")
print(summary.to_string(index=False))

# 2. DiD regression with city and week fixed effects
model = smf.ols(
    "gmv_inr ~ did + C(city) + C(week_start)",
    data=df
).fit(cov_type="HC1")

print("\n2. DiD Regression Results")
print(model.summary())

did_effect = model.params["did"]
ci_low, ci_high = model.conf_int().loc["did"]

print("\n3. DiD Effect")
print(f"Estimated incremental GMV per city per week: Rs. {did_effect:,.2f}")
print(f"95% Confidence Interval: Rs. {ci_low:,.2f} to Rs. {ci_high:,.2f}")
print(f"P-value: {model.pvalues['did']:.4f}")

# 4. Parallel trends check using only pre-rollout weeks
pre = df[df["post_period"] == 0].copy()

pre["week_index"] = (
    pre["week_start"] - pre["week_start"].min()
).dt.days // 7

trend_model = smf.ols(
    "gmv_inr ~ week_index + treatment_group:week_index + C(city)",
    data=pre
).fit(cov_type="HC1")

trend_effect = trend_model.params["treatment_group:week_index"]

print("\n4. Parallel Trends Check")
print(
    "Difference in weekly GMV trend between treatment and control: "
    f"Rs. {trend_effect:,.2f}"
)
print(
    "Pre-trend interaction p-value: "
    f"{trend_model.pvalues['treatment_group:week_index']:.4f}"
)

# 5. Save regression results
results = pd.DataFrame({
    "metric": [
        "DiD effect",
        "95% CI lower",
        "95% CI upper",
        "DiD p-value",
        "Pre-trend slope difference",
        "Pre-trend p-value"
    ],
    "value": [
        did_effect,
        ci_low,
        ci_high,
        model.pvalues["did"],
        trend_effect,
        trend_model.pvalues["treatment_group:week_index"]
    ]
})

output_path = BASE / "data" / "processed" / "did_results.csv"
results.to_csv(output_path, index=False)

print("\nResults saved to:", output_path)
print("\nDiD analysis completed!")

