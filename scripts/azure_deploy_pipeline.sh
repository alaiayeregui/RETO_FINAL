#!/usr/bin/env bash
# Deploy Mage + RabbitMQ pipeline stack to Azure Container Instances

set -euo pipefail

RESOURCE_GROUP="${RESOURCE_GROUP:-iot-pipeline-rg}"
LOCATION="${LOCATION:-westeurope}"
ACR_NAME="${ACR_NAME:-iotpipelineacr$(date +%s | tail -c 6)}"
IMAGE_NAME="iot-mage-pipeline"
IMAGE_TAG="latest"

echo "=== Build and push custom Mage image to Azure Container Registry ==="
az group create --name "$RESOURCE_GROUP" --location "$LOCATION" --output none
az acr create --resource-group "$RESOURCE_GROUP" --name "$ACR_NAME" --sku Basic --admin-enabled true
az acr login --name "$ACR_NAME"

docker build -f Dockerfile.mage -t "${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG}" .
docker push "${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG}"

ACR_PASSWORD=$(az acr credential show --name "$ACR_NAME" --query "passwords[0].value" -o tsv)

echo "=== Deploy RabbitMQ ==="
az container create \
  --resource-group "$RESOURCE_GROUP" \
  --name iot-rabbitmq \
  --image rabbitmq:3.13-management \
  --cpu 1 --memory 1.5 \
  --ports 5672 15672 \
  --dns-name-label "iot-rabbitmq-$(date +%s)" \
  --environment-variables RABBITMQ_DEFAULT_USER=guest RABBITMQ_DEFAULT_PASS=guest

echo "=== Deploy Mage (requires .env values for Elasticsearch and ESIOS) ==="
# Load from .env if present
if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

az container create \
  --resource-group "$RESOURCE_GROUP" \
  --name iot-mage \
  --image "${ACR_NAME}.azurecr.io/${IMAGE_NAME}:${IMAGE_TAG}" \
  --registry-login-server "${ACR_NAME}.azurecr.io" \
  --registry-username "$ACR_NAME" \
  --registry-password "$ACR_PASSWORD" \
  --cpu 2 --memory 4 \
  --ports 6789 \
  --dns-name-label "iot-mage-$(date +%s)" \
  --environment-variables \
    RABBITMQ_HOST=iot-rabbitmq \
    ESIOS_API_KEY="${ESIOS_API_KEY:-}" \
    ELASTICSEARCH_HOST="${ELASTICSEARCH_HOST:-}" \
    ELASTICSEARCH_PASSWORD="${ELASTICSEARCH_PASSWORD:-}" \
    ELASTICSEARCH_USE_SSL="${ELASTICSEARCH_USE_SSL:-true}"

echo "Pipeline containers deployed. Open Mage UI on port 6789 of the Mage ACI FQDN."
