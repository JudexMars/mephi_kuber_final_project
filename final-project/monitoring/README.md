# Мониторинг приложения sentiment

Команды выполняются в Ubuntu с контекстом Kubernetes `final-project`. Приложение разворачивается в namespace `sentiment`, компоненты EFK и Jaeger — в `telemetry`. Grafana и Prometheus используют отдельные PVC класса standard на control-plane учебного Minikube.

## Установка

Из каталога `final-project/monitoring` выполните:

```sh
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm upgrade --install prometheus prometheus-community/prometheus --version 31.0.2 --kube-context final-project --create-namespace -n monitoring -f prometheus-values.yaml --wait
helm upgrade --install grafana grafana/grafana --version 8.15.0 --kube-context final-project -n monitoring -f grafana-values.yaml --wait
```

Откройте два локальных проброса портов (каждый в своём терминале):

```sh
kubectl --context final-project -n monitoring port-forward svc/grafana 33000:80
kubectl --context final-project -n monitoring port-forward svc/prometheus-server 39090:80
```

В третьем терминале выполните `python3 provision.py` из того же каталога. Откройте Grafana на порту 33000 и выберите дашборд «Sentiment · наблюдаемость». Prometheus опрашивает /actuator/prometheus у рабочих реплик каждые 5 секунд. На дашборде доступны метрики памяти JVM, CPU и GC, журналы Elasticsearch и трассировки Jaeger.
