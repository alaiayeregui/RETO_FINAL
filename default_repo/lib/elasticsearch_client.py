"""Elasticsearch indexing client for Azure-hosted cluster."""

import os
from datetime import datetime
from typing import Any, Optional

from elasticsearch import Elasticsearch
from elasticsearch import Elasticsearch, ApiError

class ElasticsearchClient:
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        index_name: Optional[str] = None,
        use_ssl: Optional[bool] = None,
    ):
        self.host = host or os.getenv("ELASTICSEARCH_HOST", "localhost")
        self.port = int(port or os.getenv("ELASTICSEARCH_PORT", "9200"))
        self.user = user or os.getenv("ELASTICSEARCH_USER", "elastic")
        self.password = password or os.getenv("ELASTICSEARCH_PASSWORD", "")
        self.index_name = index_name or os.getenv(
            "ELASTICSEARCH_INDEX", "iot_climate_energy"
        )
        ssl_env = os.getenv("ELASTICSEARCH_USE_SSL", "false").lower()
        self.use_ssl = use_ssl if use_ssl is not None else ssl_env in ("1", "true", "yes")

    def _client(self) -> Elasticsearch:
        scheme = "https" if self.use_ssl else "http"
        url = f"{scheme}://{self.host}:{self.port}"
        return Elasticsearch(
            [url],
            basic_auth=(self.user, self.password),
            verify_certs=self.use_ssl,
            request_timeout=60,
        )

    def ensure_index(self) -> None:
        """Create index with mapping if it does not exist."""
        mapping = {
            "mappings": {
                "properties": {
                    "date": {"type": "date", "format": "yyyy-MM-dd||strict_date_optional_time"},
                    "country": {"type": "keyword"},
                    "avg_temperature": {"type": "float"},
                    "humidity": {"type": "float"},
                    "co2_emission": {"type": "float"},
                    "energy_consumption": {"type": "float"},
                    "renewable_share": {"type": "float"},
                    "urban_population": {"type": "float"},
                    "industrial_activity_index": {"type": "float"},
                    "energy_price": {"type": "float"},
                    "esios_pvpc": {"type": "float"},
                    "potential_savings": {"type": "float"},
                    "alert_high_consumption_price": {"type": "boolean"},
                    "alert_message": {"type": "keyword"},
                    "processed_at": {"type": "date"},
                }
            }
        }
        try:
            client = self._client()
            if not client.indices.exists(index=self.index_name):
                client.indices.create(
                    index=self.index_name,
                    mappings=mapping["mappings"],
                )
        except ElasticsearchException as exc:
            raise ConnectionError(f"Elasticsearch index setup failed: {exc}") from exc

    def index_document(self, document: dict[str, Any]) -> dict[str, Any]:
        try:
            client = self._client()
            self.ensure_index()
            doc = dict(document)
            doc.setdefault("processed_at", datetime.utcnow().isoformat())
            response = client.index(index=self.index_name, document=doc)
            return {"indexed": True, "id": response.get("_id")}
        except ElasticsearchException as exc:
            raise ConnectionError(f"Elasticsearch indexing failed: {exc}") from exc
