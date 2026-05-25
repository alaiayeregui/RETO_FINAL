#!/usr/bin/env bash
# Deploy Elasticsearch + Kibana on Azure Container Instances (ACI)
# Prerequisites: az login, resource group created

set -euo pipefail

RESOURCE_GROUP="${RESOURCE_GROUP:-iot-pipeline-rg}"
LOCATION="${LOCATION:-westeurope}"
ES_PASSWORD="${ELASTICSEARCH_PASSWORD:-$(openssl rand -base64 24)}"
ACI_NAME_ES="${ACI_NAME_ES:-iot-elasticsearch}"
ACI_NAME_KB="${ACI_NAME_KB:-iot-kibana}"
DNS_LABEL_ES="${DNS_LABEL_ES:-iot-es-$(date +%s)}"
DNS_LABEL_KB="${DNS_LABEL_KB:-iot-kb-$(date +%s)}"

echo "=== Creating resource group (if missing) ==="
az group create --name "$RESOURCE_GROUP" --location "$LOCATION" --output none

echo "=== Deploying Elasticsearch 8.x on ACI ==="
az container create \
  --resource-group "$RESOURCE_GROUP" \
  --name "$ACI_NAME_ES" \
  --image docker.elastic.co/elasticsearch/elasticsearch:8.12.0 \
  --cpu 2 --memory 4 \
  --ports 9200 \
  --dns-name-label "$DNS_LABEL_ES" \
  --environment-variables \
    discovery.type=single-node \
    xpack.security.enabled=true \
    xpack.security.http.ssl.enabled=false \
    ELASTIC_PASSWORD="$ES_PASSWORD" \
  --output table

ES_FQDN=$(az container show \
  --resource-group "$RESOURCE_GROUP" \
  --name "$ACI_NAME_ES" \
  --query ipAddress.fqdn -o tsv)

echo "Elasticsearch FQDN: ${ES_FQDN}"
echo "Elasticsearch URL: http://${ES_FQDN}:9200"
echo "User: elastic | Password: ${ES_PASSWORD}"

echo "=== Waiting for Elasticsearch to be ready ==="
sleep 45

echo "=== Creating index with mapping ==="
curl -s -u "elastic:${ES_PASSWORD}" \
  -X PUT "http://${ES_FQDN}:9200/iot_climate_energy" \
  -H "Content-Type: application/json" \
  -d @"$(dirname "$0")/../elasticsearch/index_mapping.json"

echo ""
echo "=== Deploying Kibana on ACI ==="
az container create \
  --resource-group "$RESOURCE_GROUP" \
  --name "$ACI_NAME_KB" \
  --image docker.elastic.co/kibana/kibana:8.12.0 \
  --cpu 1 --memory 2 \
  --ports 5601 \
  --dns-name-label "$DNS_LABEL_KB" \
  --environment-variables \
    ELASTICSEARCH_HOSTS="http://${ES_FQDN}:9200" \
    ELASTICSEARCH_USERNAME=elastic \
    ELASTICSEARCH_PASSWORD="$ES_PASSWORD" \
  --output table

KB_FQDN=$(az container show \
  --resource-group "$RESOURCE_GROUP" \
  --name "$ACI_NAME_KB" \
  --query ipAddress.fqdn -o tsv)

echo ""
echo "=== Deployment summary ==="
echo "Kibana URL: http://${KB_FQDN}:5601"
echo "Update your .env:"
echo "  ELASTICSEARCH_HOST=${ES_FQDN}"
echo "  ELASTICSEARCH_PORT=9200"
echo "  ELASTICSEARCH_USER=elastic"
echo "  ELASTICSEARCH_PASSWORD=${ES_PASSWORD}"
echo "  ELASTICSEARCH_USE_SSL=false"
