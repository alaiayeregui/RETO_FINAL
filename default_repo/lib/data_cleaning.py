"""Pandas-based cleaning and outlier filtering."""

from typing import Any

import pandas as pd

REQUIRED_COLUMNS = [
    "date",
    "country",
    "avg_temperature",
    "humidity",
    "co2_emission",
    "energy_consumption",
    "renewable_share",
    "urban_population",
    "industrial_activity_index",
    "energy_price",
]

TEMP_MIN = -40.0
TEMP_MAX = 60.0
HUMIDITY_MIN = 0.0
HUMIDITY_MAX = 100.0


def clean_record(record: dict[str, Any]) -> pd.DataFrame:
    """Return cleaned DataFrame (0 or 1 row) after null and outlier removal."""
    df = pd.DataFrame([record])
    df = df.dropna(subset=REQUIRED_COLUMNS)
    if df.empty:
        return df

    df = df[
        (df["avg_temperature"] >= TEMP_MIN)
        & (df["avg_temperature"] <= TEMP_MAX)
        & (df["humidity"] >= HUMIDITY_MIN)
        & (df["humidity"] <= HUMIDITY_MAX)
    ]
    return df


def compute_alert(
    energy_consumption: float,
    esios_pvpc: float,
    percentile_90: float,
    pvpc_high_threshold: float,
) -> tuple[bool, str]:
    """
    Alert when consumption exceeds 90th percentile AND ESIOS price is high.
    Returns (alert_flag, alert_message).
    """
    high_consumption = energy_consumption > percentile_90
    high_price = esios_pvpc >= pvpc_high_threshold

    if high_consumption and high_price:
        return (
            True,
            f"ALERT: consumption={energy_consumption:.2f} > p90={percentile_90:.2f} "
            f"and PVPC={esios_pvpc:.2f} >= threshold={pvpc_high_threshold:.2f}",
        )
    return False, ""
