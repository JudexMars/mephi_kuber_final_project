#!/usr/bin/env bash
# Run after Elasticsearch and Kibana become Ready in the lab.
set -euo pipefail
es=(kubectl --context final-project -n telemetry exec deploy/elasticsearch -- curl --fail --silent --show-error)
"${es[@]}" -X PUT http://localhost:9200/_index_template/sentiment-lab -H 'Content-Type: application/json' -d '{
  "index_patterns": ["sentiment-logs-*"],
  "template": { "settings": { "number_of_shards": 1, "number_of_replicas": 0 } }
}'
"${es[@]}" -X POST http://kibana:5601/api/data_views/data_view -H 'kbn-xsrf: true' -H 'Content-Type: application/json' -d '{
  "override": true,
  "data_view": {
    "id": "sentiment-lab",
    "name": "Sentiment application logs",
    "title": "sentiment-logs-*",
    "timeFieldName": "@timestamp",
    "allowNoIndex": true
  }
}'
