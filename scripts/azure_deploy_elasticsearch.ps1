# Deploy Elasticsearch + Kibana on Azure Container Instances (PowerShell)

$ErrorActionPreference = "Stop"

$ResourceGroup = if ($env:RESOURCE_GROUP) { $env:RESOURCE_GROUP } else { "iot-pipeline-rg" }
$Location = if ($env:LOCATION) { $env:LOCATION } else { "westeurope" }
$EsPassword = if ($env:ELASTICSEARCH_PASSWORD) { $env:ELASTICSEARCH_PASSWORD } else { -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 24 | ForEach-Object { [char]$_ }) }
$DnsLabelEs = "iot-es-$(Get-Date -Format 'yyyyMMddHHmmss')"
$DnsLabelKb = "iot-kb-$(Get-Date -Format 'yyyyMMddHHmmss')"

Write-Host "Creating resource group..."
az group create --name $ResourceGroup --location $Location --output none

Write-Host "Deploying Elasticsearch..."
az container create `
  --resource-group $ResourceGroup `
  --name iot-elasticsearch `
  --image docker.elastic.co/elasticsearch/elasticsearch:8.12.0 `
  --cpu 2 --memory 4 `
  --ports 9200 `
  --dns-name-label $DnsLabelEs `
  --environment-variables `
    discovery.type=single-node `
    xpack.security.enabled=true `
    xpack.security.http.ssl.enabled=false `
    ELASTIC_PASSWORD=$EsPassword

$EsFqdn = az container show --resource-group $ResourceGroup --name iot-elasticsearch --query ipAddress.fqdn -o tsv
Write-Host "Elasticsearch: http://${EsFqdn}:9200 (elastic / $EsPassword)"

Start-Sleep -Seconds 45

$mappingPath = Join-Path $PSScriptRoot "..\elasticsearch\index_mapping.json"
curl.exe -s -u "elastic:${EsPassword}" -X PUT "http://${EsFqdn}:9200/iot_climate_energy" -H "Content-Type: application/json" -d "@$mappingPath"

Write-Host "Deploying Kibana..."
az container create `
  --resource-group $ResourceGroup `
  --name iot-kibana `
  --image docker.elastic.co/kibana/kibana:8.12.0 `
  --cpu 1 --memory 2 `
  --ports 5601 `
  --dns-name-label $DnsLabelKb `
  --environment-variables `
    ELASTICSEARCH_HOSTS="http://${EsFqdn}:9200" `
    ELASTICSEARCH_USERNAME=elastic `
    ELASTICSEARCH_PASSWORD=$EsPassword

$KbFqdn = az container show --resource-group $ResourceGroup --name iot-kibana --query ipAddress.fqdn -o tsv
Write-Host "Kibana: http://${KbFqdn}:5601"
