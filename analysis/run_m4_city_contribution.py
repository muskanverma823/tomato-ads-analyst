
import pandas as pd
from itertools import permutations

df = pd.read_csv(
    "data/processed/m4_city_week_metrics.csv"
)

factors = ["total_sessions", "conversion_rate", "aov_inr"]

results = []

for city in sorted(df["city"].unique()):

    city_data = df[df["city"] == city]

    w20 = city_data[
        city_data["week_number"] == 20
    ].iloc[0]

    w21 = city_data[
        city_data["week_number"] == 21
    ].iloc[0]

    values = {
        factor: (
            float(w20[factor]),
            float(w21[factor])
        )
        for factor in factors
    }

    contributions = {
        factor: 0.0 for factor in factors
    }

    for order in permutations(factors):

        current = {
            factor: values[factor][0]
            for factor in factors
        }

        previous_gmv = (
            current["total_sessions"]
            * current["conversion_rate"]
            * current["aov_inr"]
        )

        for factor in order:

            current[factor] = values[factor][1]

            new_gmv = (
                current["total_sessions"]
                * current["conversion_rate"]
                * current["aov_inr"]
            )

            contributions[factor] += (
                new_gmv - previous_gmv
            ) / 6

            previous_gmv = new_gmv

    results.append({
        "city": city,
        "week20_gmv": float(w20["gmv_inr"]),
        "week21_gmv": float(w21["gmv_inr"]),
        "gmv_change": float(
            w21["gmv_inr"] - w20["gmv_inr"]
        ),
        "traffic_contribution": contributions[
            "total_sessions"
        ],
        "conversion_contribution": contributions[
            "conversion_rate"
        ],
        "aov_contribution": contributions[
            "aov_inr"
        ]
    })

result = pd.DataFrame(results)

result = result.sort_values(
    "gmv_change"
)

print("\nCITY-WISE GMV CONTRIBUTION")
print("=" * 110)
print(result.round(2).to_string(index=False))

result.to_csv(
    "data/processed/m4_city_contributions.csv",
    index=False
)

print("\nSaved: data/processed/m4_city_contributions.csv")
