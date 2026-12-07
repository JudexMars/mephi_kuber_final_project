# Журналы и трассировки для Grafana

Эти компоненты работают в контексте Kubernetes `final-project`, в namespace `telemetry`. В приложении `sentiment` HTTP-наблюдения Spring создают серверные спаны. Micrometer Tracing и Brave передают их в Zipkin-приёмник Jaeger. Контроллер пишет структурированное событие `Sentiment classified` в stdout. В событие попадают класс результата, traceId и spanId. Исходный текст запроса контроллер в журнал не записывает.

## Установка

Из корня проекта примените манифест и проверьте готовность:

```sh
kubectl --context final-project apply -f final-project/telemetry/stack.yaml
kubectl --context final-project -n telemetry rollout status deployment/elasticsearch
kubectl --context final-project -n telemetry rollout status daemonset/fluent-bit
kubectl --context final-project -n telemetry rollout status deployment/jaeger
kubectl --context final-project -n telemetry rollout status deployment/kibana
```

После готовности выполните `bash final-project/telemetry/init-index.sh` для настройки шаблона односерверного индекса и представления данных в Kibana.

Minikube хранит локальный PVC Elasticsearch на worker `final-project-m02`. В манифесте узел закреплён через nodeSelector. Init-контейнер выдаёт владельцу процесса Elasticsearch (UID 1000) права на каталог данных. Без этого шага на локальном hostPath первый запуск завершился ошибкой доступа к `node.lock`.

Fluent Bit работает на каждом узле, читает CRI-файлы контейнеров в namespace `sentiment` и раскрывает JSON приложения. Elasticsearch принимает события по адресу `http://elasticsearch.telemetry:9200`. Индекс — `sentiment-logs-app`, ключ времени — `@timestamp`.

Для стенда приложение использует переменные:

```text
MANAGEMENT_TRACING_SAMPLING_PROBABILITY=1.0
MANAGEMENT_ZIPKIN_TRACING_ENDPOINT=http://jaeger.telemetry:9411/api/v2/spans
```

Jaeger хранит до 4000 трасс в оперативной памяти. После перезапуска пода для демонстрации следует заново выполнить запрос. Его API доступно Grafana по адресу `http://jaeger.telemetry:16686`. Интерфейс Kibana можно открыть после `kubectl --context final-project -n telemetry port-forward service/kibana 5601:5601`.

## Проверка корреляции

После развёртывания приложения выполните `python3 final-project/telemetry/check-correlation.py` из среды с настроенным kubectl. Скрипт открывает временные port-forward только на loopback, отправляет в API запрос с новым заголовком W3C traceparent, находит соответствующий документ в Elasticsearch и по тому же идентификатору читает трассу Jaeger. Успешная проверка также требует совпадения spanId и класса тональности.
