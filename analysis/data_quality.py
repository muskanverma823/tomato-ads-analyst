"""Source-data profiling and validation entry point."""
from pathlib import Path
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

def main() -> None:
    for path in sorted(RAW.glob("*.csv")):
        df = pd.read_csv(path)
        print(f"{path.name}: rows={len(df):,}, columns={len(df.columns)}")
        print("columns:", ", ".join(df.columns))

if __name__ == "__main__":
    main()
