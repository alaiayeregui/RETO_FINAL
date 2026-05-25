import os
import pandas as pd
from mage_ai.data_preparation.decorators import transformer
from default_repo.lib.paths import ensure_sys_path

# 1. Configurar paths
ensure_sys_path()

# 2. Imports locales
from default_repo.lib.data_cleaning import clean_record, compute_alert
from default_repo.lib.esios_client import ESIOSClient
from default_repo.lib.rabbitmq_client import RabbitMQClient

@transformer
def transform(data, *args, **kwargs):
    CONSUMPTION_P90 = float(os.getenv("ENERGY_CONSUMPTION_P90", "12641.2640"))
    PVPC_HIGH_THRESHOLD = float(os.getenv("PVPC_HIGH_THRESHOLD", "100.0"))
    
    rabbit = RabbitMQClient()
    esios = ESIOSClient()
    enriched_rows = []

    messages = []
    try:
        msg = rabbit.consume_one(timeout_seconds=5)
        if msg:
            messages.append(msg)
    except Exception as exc:
        print(f"RabbitMQ consume error: {exc}")

    if not messages and data is not None and hasattr(data, 'empty') and not data.empty:
        messages = data.to_dict(orient="records")

    for record in messages:
        cleaned = clean_record(record)
        if cleaned.empty:
            continue

        # CORREGIDO: Añadido
        row = cleaned.iloc.to_dict()
        record_date = str(row.get("date", ""))[:10]

        try:
            esios_pvpc = esios.get_pvpc_for_date(record_date)
        except Exception as exc:
            esios_pvpc = None

        if esios_pvpc is None:
            esios_pvpc = float(row.get("energy_price", 0))

        energy_price = float(row["energy_price"])
        potential_savings = ESIOSClient.compute_potential_savings(
            energy_price, 
            esios_pvpc
        )

        alert_flag, alert_msg = compute_alert(
            energy_consumption=float(row["energy_consumption"]),
            esios_pvpc=esios_pvpc,
            percentile_90=CONSUMPTION_P90,
            pvpc_high_threshold=PVPC_HIGH_THRESHOLD,
        )

        enriched_rows.append({
            **row,  # CORREGIDO: en minúsculas
            "esios_pvpc": esios_pvpc,
            "potential_savings": potential_savings,
            "alert_high_consumption_price": alert_flag,
            "alert_message": alert_msg,
        })

    return pd.DataFrame(enriched_rows)