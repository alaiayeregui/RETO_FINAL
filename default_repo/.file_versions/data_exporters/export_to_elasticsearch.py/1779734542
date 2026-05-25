"""
Mage Data Exporter: sends enriched JSON documents to Elasticsearch on Azure.
"""

import pandas as pd

from default_repo.lib.paths import ensure_sys_path
from mage_ai.data_preparation.decorators import data_exporter

ensure_sys_path()

from default_repo.lib.elasticsearch_client import ElasticsearchClient


@data_exporter
def export_data(data, *args, **kwargs):
    """Index each enriched record into Elasticsearch."""
    if data is None or data.empty:
        print("No data to export to Elasticsearch.")
        return

    es_client = ElasticsearchClient()
    success_count = 0
    error_count = 0

    for _, row in data.iterrows():
        document = row.to_dict()
        for key, value in list(document.items()):
            if pd.isna(value):
                document[key] = None

        try:
            result = es_client.index_document(document)
            success_count += 1
            print(f"Indexed document id={result.get('id')}")
        except ConnectionError as exc:
            error_count += 1
            print(f"Elasticsearch export error: {exc}")

    print(f"Export complete: {success_count} indexed, {error_count} errors.")
