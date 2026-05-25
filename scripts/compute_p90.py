"""Utility to compute energy_consumption 90th percentile from the CSV."""

import sys
from pathlib import Path

import pandas as pd

csv_path = Path(__file__).resolve().parents[1] / "global_climate_energy_2020_2024.csv"
df = pd.read_csv(csv_path, usecols=["energy_consumption"])
p90 = df["energy_consumption"].quantile(0.90)
print(f"ENERGY_CONSUMPTION_P90={p90:.4f}")
