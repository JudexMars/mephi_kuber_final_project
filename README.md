# Анализ тональности в двухузловом Minikube

Java-сервис классифицирует английский и русский текст. Три реплики принимают HTTP-запросы через Ingress или LoadBalancer. Горизонтальное масштабирование использует среднюю загрузку CPU. Prometheus собирает метрики Micrometer, Fluent Bit передаёт журналы в Elasticsearch, а Jaeger принимает HTTP-спаны приложения. В Grafana эти данные доступны на одном дашборде.

## Получение рабочей копии

```sh
git clone https://github.com/JudexMars/mephi_kuber_final_project.git sentiment-lab
cd sentiment-lab
```

Команды ниже рассчитаны на Linux или Linux-ВМ с Docker, kubectl, Minikube, Helm, Maven, JDK 17+ и Python 3. Для первого запуска нужен доступ к реестрам образов, репозиториям Maven и Helm. Для двухузлового стенда в Colima использовались 8 vCPU и 18 ГиБ ОЗУ.

## Приложение и кластер

Сначала из корня клона запустите кластер и соберите образ:

```sh
minikube start -p final-project --driver=docker --cpus=4 --memory=8192mb --nodes=2
minikube -p final-project addons enable metrics-server
minikube -p final-project addons enable ingress
kubectl --context final-project get nodes
mvn -f final-project/app/pom.xml clean package
docker build -t sentiment:1.0.0 final-project/app
docker image inspect sentiment:1.0.0 --format '{{.Size}}'
minikube -p final-project image load sentiment:1.0.0
```

Поднимите сбор журналов и трассировок, затем приложение:

```sh
kubectl --context final-project apply -f final-project/telemetry/stack.yaml
kubectl --context final-project -n telemetry rollout status deployment/elasticsearch
kubectl --context final-project -n telemetry rollout status deployment/kibana
kubectl --context final-project -n telemetry rollout status deployment/jaeger
kubectl --context final-project -n telemetry rollout status daemonset/fluent-bit
bash final-project/telemetry/init-index.sh
kubectl --context final-project apply -f final-project/k8s/workload.yaml
kubectl --context final-project apply -f final-project/k8s/routing.yaml
kubectl --context final-project apply -f final-project/k8s/hpa.yaml
kubectl --context final-project -n sentiment rollout status deployment/sentiment
```

## Как проверить

```sh
curl -H 'Host: sentiment.test' "http://$(minikube -p final-project ip)/api/sentiment?text=hello"
kubectl --context final-project -n sentiment get pods,svc,ingress,hpa
python3 final-project/telemetry/check-correlation.py
```

Корреляционная проверка отправляет запрос с новым traceId, сравнивает результат HTTP с записью Elasticsearch и подтверждает совпадение spanId со спаном Jaeger. Для демонстрации LoadBalancer и наблюдения за масштабированием используйте команды в [инструкции к Kubernetes](final-project/k8s/README.md).

## Мониторинг

Установите Prometheus и Grafana через Helm и загрузите дашборд по [инструкции](final-project/monitoring/README.md).
