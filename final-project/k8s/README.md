# Развёртывание в Minikube

Все команды Kubernetes ниже выполняются в Ubuntu внутри Colima. Профиль Minikube и контекст kubectl называются `final-project`. Относительные пути приведены от корня проекта, где находятся каталоги `app/` и `k8s/`. Для запуска нужны Minikube, Docker и kubectl, для сборки JAR — JDK 17+ и Maven.

## Сборка и запуск

```sh
minikube start -p final-project --driver=docker --cpus=4 --memory=8192mb --nodes=2
minikube -p final-project addons enable metrics-server
minikube -p final-project addons enable ingress
mvn -f app/pom.xml clean package
docker build -t sentiment:1.0.0 app
docker image inspect sentiment:1.0.0 --format '{{.Size}}'
minikube -p final-project image load sentiment:1.0.0
kubectl --context final-project apply -f k8s/workload.yaml
kubectl --context final-project apply -f k8s/routing.yaml
kubectl --context final-project apply -f k8s/hpa.yaml
kubectl --context final-project -n sentiment rollout status deployment/sentiment
```

Метрики приложения доступны по внутреннему адресу `http://sentiment.sentiment.svc.cluster.local:8080/actuator/prometheus`. Контейнер отправляет spans в Zipkin-приёмник Jaeger в namespace `telemetry`. Readiness probe использует `/actuator/health`. Сервис пересылает запросы готовым репликам.

## Доступ к сервису

Запустите в отдельном терминале ВМ `minikube -p final-project tunnel`. Туннель делает сервис типа LoadBalancer доступным из Ubuntu. В этой конфигурации с Docker-драйвером он назначил адрес loopback. Вторая команда ниже отправляет запрос через Ingress по имени хоста из манифеста.

```sh
lb_ip=$(kubectl --context final-project -n sentiment get svc sentiment -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl "http://${lb_ip}:8080/api/sentiment?text=hello"
curl -H 'Host: sentiment.test' "http://$(minikube -p final-project ip)/api/sentiment?text=awful"
```

## Демонстрация HPA

Начните с трёх готовых реплик и убедитесь, что HPA получает метрики CPU. В отдельном терминале внутри ВМ выполните `python3 k8s/load.py`. Скрипт использует локальный Ingress учебного профиля и 14 клиентов с общей верхней границей 140 запросов в секунду в течение 180 секунд. Следите за числом реплик и событиями:

```sh
kubectl --context final-project -n sentiment get hpa -w
kubectl --context final-project -n sentiment get pods -l app=sentiment -o wide
kubectl --context final-project -n sentiment describe hpa sentiment
```

Целевая утилизация CPU — 70% от запроса 100m на контейнер. HPA может увеличить число реплик с трёх до шести. После спада нагрузки контроллер ждёт стабилизации рекомендаций в течение 90 секунд перед уменьшением числа реплик.

## Проверенный образ

На ARM64 Docker вернул 65 590 292 байта для OCI-образа `sentiment:1.0.0`. Экспорт полностью распакованной файловой системы созданного контейнера занял 97 559 552 байта. Размер обоих представлений ниже 150 000 000 байт. Docker также выводит показатель DISK USAGE 164 MB, учитывающий одновременное локальное хранение сжатого содержимого и распакованных слоёв.

На проверенном стенде туннель работает в Ubuntu с привязкой к loopback. У LoadBalancer адрес `127.0.0.1:8080`, у Ingress — адрес узла `192.168.58.2`, хост `sentiment.test`. Снимки исходников и выводов находятся в каталоге «Снимки» архива.

В исходной точке HPA показывал 12% при цели 70%, у Deployment были готовы три реплики. При первом запуске с восемью клиентами и коротким текстом сервис ответил HTTP 200 на все 11 952 запроса, утилизация оставалась ниже цели. После увеличения числа клиентов и длины текста HPA зафиксировал 79% и сменил размер Deployment с трёх на четыре. Событие SuccessfulRescale указывает причину — CPU выше цели. Все четыре реплики прошли readiness-проверку.

В основном опыте за 180 секунд получено 25 102 ответа HTTP 200 и ноль ошибок. После снижения CPU HPA записал второе событие SuccessfulRescale с причиной All metrics below target. В контрольной точке HPA показывал 29% при цели 70%, у Deployment снова были готовы три реплики.
