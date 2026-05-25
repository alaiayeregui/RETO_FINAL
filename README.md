# IoT Climate & Energy Data Pipeline

End-to-end pipeline that simulates real-time sensor capture from a climate/energy CSV, streams records through **RabbitMQ**, enriches them with **ESIOS PVPC** (Red Eléctrica de España, indicator 1001), and indexes results in **Elasticsearch on Azure**, visualised in **Kibana**.

## Architecture

```mermaid
flowchart LR
    CSV[global_climate_energy CSV] --> Loader[Mage Data Loader]
    Loader -->|JSON topic| RMQ[RabbitMQ]
    RMQ --> Transformer[Mage Transformer]
    Transformer -->|ESIOS REST| API[api.esios.ree.es]
    Transformer --> Exporter[Mage Data Exporter]
    Exporter --> ES[Elasticsearch Azure]
    ES --> Kibana[Kibana Dashboard]
```

| Step | Block | Responsibility |
|------|-------|----------------|
| Capture | `capture_sensor_data` | Read CSV row-by-row (10 s interval), publish JSON to RabbitMQ topic |
| Cleaning | `process_and_enrich` | Drop nulls/outliers (Pandas), call ESIOS, compute `potential_savings` |
| Loading | `export_to_elasticsearch` | Index enriched documents to Azure ES (`elasticsearch-py`) |
| Visualisation | Kibana | Time series, heat map, alert table |

## Project structure

```
final_cursor/
├── global_climate_energy_2020_2024.csv
├── docker-compose.yml
├── docker-compose.azure.yml
├── Dockerfile.mage
├── .env.example
├── lib/                          # Shared modules (pika, ESIOS, ES)
├── default_repo/pipelines/iot_pipeline/
│   ├── data_loaders/capture_sensor_data.py
│   ├── transformers/process_and_enrich.py
│   └── data_exporters/export_to_elasticsearch.py
├── elasticsearch/index_mapping.json
├── kibana/VISUALIZATIONS.md
└── scripts/
    ├── azure_deploy_elasticsearch.sh
    ├── azure_deploy_elasticsearch.ps1
    └── azure_deploy_pipeline.sh
```

## Prerequisites

- [Docker](https://www.docker.com/) & Docker Compose
- [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) (for cloud deployment)
- ESIOS API token: [https://www.esios.ree.es/es/pagina/api](https://www.esios.ree.es/es/pagina/api)

## Quick start (local)

### 1. Configure environment

```powershell
copy .env.example .env
# Edit .env: set ESIOS_API_KEY and Elasticsearch credentials
```

### 2. Start infrastructure

```powershell
# Mage (6789) + RabbitMQ (15672 management UI)
docker compose up -d --build

# Optional: local Elasticsearch + Kibana
docker compose --profile local-es up -d
```

| Service | URL |
|---------|-----|
| Mage UI | http://localhost:6789 |
| RabbitMQ Management | http://localhost:15672 (guest/guest) |
| Kibana (profile) | http://localhost:5601 |

### 3. Run the pipeline

1. Open Mage → project `default_repo` → pipeline `iot_pipeline`
2. Run all blocks (or enable schedule `sensor_capture_every_10s` for periodic capture)
3. Each run reads **one CSV row** (configurable via `MAX_ROWS_PER_RUN`), waits `SIMULATION_INTERVAL_SECONDS` (default 10), publishes to RabbitMQ, processes, and exports to Elasticsearch

### 4. Reset CSV cursor

Delete the state file inside the Mage container:

```powershell
docker exec iot_mage rm -f /tmp/iot_capture_row.txt
```

## Explicit data mapping (Loader)

```python
MAPPING = {
    "date": "date",
    "country": "country",
    "avg_temperature": "float",
    "energy_consumption": "float",
    # ... see capture_sensor_data.py
}
```

## RabbitMQ topology

| Setting | Value |
|---------|-------|
| Exchange | `iot.sensors` (topic) |
| Routing key | `sensor.climate` |
| Queue | `iot.processing` |

## ESIOS enrichment

- Endpoint: `GET https://api.esios.ree.es/indicators/1001`
- Header: `x-api-key: <ESIOS_API_KEY>`
- Output fields: `esios_pvpc`, `potential_savings` (= `energy_price - esios_pvpc`)

## Azure deployment

### Elasticsearch + Kibana (ACI)

**Linux/macOS:**

```bash
chmod +x scripts/azure_deploy_elasticsearch.sh
./scripts/azure_deploy_elasticsearch.sh
```

**Windows (PowerShell):**

```powershell
.\scripts\azure_deploy_elasticsearch.ps1
```

Copy the printed `ELASTICSEARCH_HOST` and password into `.env`.

### Pipeline stack on Azure

```bash
# Build custom Mage image and deploy to ACR + ACI
chmod +x scripts/azure_deploy_pipeline.sh
./scripts/azure_deploy_pipeline.sh
```

Or extend local compose for Azure ES:

```powershell
docker compose -f docker-compose.yml -f docker-compose.azure.yml up -d --build
```

### Index mapping (date + floats)

Applied automatically by `ElasticsearchClient.ensure_index()` or manually:

```bash
curl -u elastic:PASSWORD -X PUT "http://ES_HOST:9200/iot_climate_energy" \
  -H "Content-Type: application/json" \
  -d @elasticsearch/index_mapping.json
```

## Kibana visualisations

See [kibana/VISUALIZATIONS.md](kibana/VISUALIZATIONS.md) for step-by-step creation of:

1. **Time series** — `energy_consumption` vs `esios_pvpc`
2. **Heat map** — `co2_emission` by `industrial_activity_index` and `country`
3. **Alert log** — records where `alert_high_consumption_price` is true

## Workflow checklist

- [x] **Capture** — Mage Data Loader reads CSV → RabbitMQ topic
- [x] **Cleaning** — Transformer removes nulls and temperature/humidity outliers
- [x] **Enrichment** — ESIOS PVPC (1001) + `potential_savings`
- [x] **Loading** — Data Exporter → Elasticsearch (Azure or local profile)
- [x] **Visualisation** — Kibana charts per `kibana/VISUALIZATIONS.md`

## Problems and challenges

| Challenge | Mitigation |
|-----------|------------|
| ESIOS rate limits / missing token | `try/except` on REST calls; fallback to CSV `energy_price` |
| RabbitMQ timing between blocks | Consumer uses `basic_get`; upstream DataFrame fallback if queue empty |
| Large CSV (36k+ rows) | Stateful row pointer + `MAX_ROWS_PER_RUN=1` per execution |
| Azure ACI cold start | 45 s wait after ES deploy before creating index |
| PVPC units vs CSV `energy_price` | Thresholds configurable; validate scales in Kibana |

## Possible improvements

- **Streaming**: Replace polling with a dedicated RabbitMQ consumer service and Mage trigger via webhook
- **Kafka**: Swap RabbitMQ for higher throughput multi-consumer scenarios
- **Delta Lake**: Archive raw + enriched batches in Azure Data Lake
- **ML**: Anomaly detection on `energy_consumption` using Elasticsearch ML jobs
- **IaC**: Terraform/Bicep instead of shell scripts for reproducible Azure infra
- **Secrets**: Azure Key Vault for `ESIOS_API_KEY` and Elasticsearch passwords

## Alternatives considered

| Component | Alternative |
|-----------|-------------|
| Orchestration | Apache Airflow, Prefect instead of Mage.ai |
| Message broker | Apache Kafka, Azure Service Bus |
| Storage | Azure Cosmos DB, TimescaleDB, InfluxDB for time-series |
| Pricing API | OMIE public data, ENTSO-E transparency platform |
| Cloud ES | Elastic Cloud on Azure (managed) vs ACI self-hosted |

## Libraries

- `pika` — RabbitMQ
- `pandas` — cleaning / outliers
- `requests` — ESIOS REST
- `elasticsearch` — Azure indexing

## License

Academic / project use — dataset `global_climate_energy_2020_2024.csv` included for simulation.
