"""ESIOS (Red Eléctrica de España) REST client for PVPC indicator 1001."""

import os
from datetime import datetime, timedelta
from typing import Any, Optional

import requests


class ESIOSClient:
    BASE_URL = "https://api.esios.ree.es"
    INDICATOR_PVPC = 1001

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ESIOS_API_KEY", "")

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json; application/vnd.esios-api-v2+json",
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers

    def get_pvpc_for_date(self, record_date: str) -> Optional[float]:
        """
        Fetch PVPC (indicator 1001) for the given record date (YYYY-MM-DD).
        Returns the average hourly value for that day, or None on failure.
        """
        try:
            dt = datetime.strptime(str(record_date)[:10], "%Y-%m-%d")
        except ValueError:
            return None

        start = dt.strftime("%Y-%m-%dT00:00:00+00:00")
        end = (dt + timedelta(days=1)).strftime("%Y-%m-%dT00:00:00+00:00")

        url = f"{self.BASE_URL}/indicators/{self.INDICATOR_PVPC}"
        params = {
            "start_date": start,
            "end_date": end,
            "time_trunc": "hour",
        }

        try:
            response = requests.get(
                url,
                headers=self._headers(),
                params=params,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            values = self._extract_values(data)
            if not values:
                return None
            return sum(values) / len(values)
        except requests.RequestException:
            return None

    @staticmethod
    def _extract_values(data: dict[str, Any]) -> list[float]:
        indicator = data.get("indicator", data)
        values_raw = indicator.get("values", [])
        result = []
        for item in values_raw:
            val = item.get("value")
            if val is not None:
                try:
                    result.append(float(val))
                except (TypeError, ValueError):
                    continue
        return result

    @staticmethod
    def compute_potential_savings(energy_price: float, pvpc: float) -> float:
        """Positive value means CSV price is above PVPC (potential to save)."""
        return round(float(energy_price) - float(pvpc), 4)
