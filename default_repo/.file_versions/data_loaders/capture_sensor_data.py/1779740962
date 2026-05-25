from mage_ai.data_preparation.decorators import data_loader
from default_repo.lib.paths import ensure_sys_path
import os
import time
import pandas as pd

# 1. Asegurar paths ANTES de importar librerías propias
ensure_sys_path()
from default_repo.lib.rabbitmq_client import RabbitMQClient

# Configuración
MAPPING = {
    "date": "date",
    "country": "country",
    "avg_temperature": "float",
    "humidity": "float",
    "co2_emission": "float",
    "energy_consumption": "float",
    "renewable_share": "float",
    "urban_population": "float",
    "industrial_activity_index": "float",
    "energy_price": "float",
}

COLUMNS = list(MAPPING.keys())
STATE_FILE = os.getenv("CAPTURE_STATE_FILE", "/tmp/iot_capture_row.txt")
MAX_ROWS_PER_RUN = int(os.getenv("MAX_ROWS_PER_RUN", "1"))
SIMULATION_INTERVAL_SECONDS = int(os.getenv("SIMULATION_INTERVAL_SECONDS", "10"))

def _resolve_csv_path() -> str:
    ruta_fija = "/home/src/default_repo/global_climate_energy_2020_2024.csv"
    if os.path.isfile(ruta_fija):
        return ruta_fija
    return os.getenv("CSV_DATA_PATH", ruta_fija)

def _read_state() -> int:
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except (FileNotFoundError, ValueError):
        return 0

def _write_state(row_index: int) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write(str(row_index))

def _apply_mapping(df: pd.DataFrame) -> pd.DataFrame:
    for col, dtype in MAPPING.items():
        if col not in df.columns:
            continue
        if dtype == "date":
            df[col] = pd.to_datetime(df[col]).dt.strftime("%Y-%m-%d")
        elif dtype == "float":
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df[COLUMNS]

@data_loader
def load_data(*args, **kwargs):
    csv_path = _resolve_csv_path()
    start_row = _read_state()
    rabbit = RabbitMQClient()
    captured_rows = []

    try:
        # skiprows=range(1, start_row + 1) para saltar filas correctamente
        chunk = pd.read_csv(
            csv_path,
            skiprows=range(1, start_row + 1),
            nrows=MAX_ROWS_PER_RUN,
        )
    except Exception as exc:
        raise RuntimeError(f"Failed to read CSV at row {start_row}: {exc}")

    if chunk.empty:
        _write_state(0) # Reiniciar si llegamos al final
        return pd.DataFrame(columns=COLUMNS)

    chunk = _apply_mapping(chunk)

    for _, row in chunk.iterrows():
        record = row.to_dict()
        try:
            rabbit.publish(record)
            captured_rows.append(record)
        except Exception as exc:
            print(f"RabbitMQ publish error: {exc}")

        if SIMULATION_INTERVAL_SECONDS > 0 and len(captured_rows) < MAX_ROWS_PER_RUN:
            time.sleep(SIMULATION_INTERVAL_SECONDS)

    _write_state(start_row + len(captured_rows))
    return pd.DataFrame(captured_rows)