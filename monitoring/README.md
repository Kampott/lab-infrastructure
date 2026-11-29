# Стек мониторинга

Portainer — панель Docker: контейнеры, образы, тома и сети. Prometheus собирает метрики, Grafana показывает дашборды, Uptime Kuma следит за доступностью.

Предполагается, что репозиторий уже клонирован в целевую папку на сервере, см. [README.md](../README.md).

## Запуск

Стек развёртывается автоматически сценарием непрерывной поставки `.github/workflows/cd.yml` (после корневого стека, создающего сеть `lab-network`). Команды ниже можно использовать для ручного запуска из корня репозитория:

```bash
cd monitoring

docker compose up -d 
```

Далее должны появиться надписи

> ✔ Container uptime-kuma                 Started

> ✔ Container lab-monitoring-prometheus-1 Started

> ✔ Container lab-monitoring-grafana-1    Started

> ✔ Container portainer                   Started

Сервис `portainer` доступен на порту 9443 (https) и 9000 (http).

## Порты сервисов

Проект compose называется `lab-monitoring` (`name:` в `monitoring/docker-compose.yml`). У сервисов без `container_name` имя контейнера получается `<проект>-<сервис>-1`.

| Сервис в compose | Имя контейнера | Порт на хосте | Назначение |
| --- | --- | --- | --- |
| `portainer` | `portainer` | 9000 / 9443 | админка Docker (http/https) |
| `grafana` | `lab-monitoring-grafana-1` | 3003 (внутри 3000) | дашборды |
| `prometheus` | `lab-monitoring-prometheus-1` | 9090 | запросы и Targets |
| `uptime_kuma` | `uptime-kuma` | 3001 | панель мониторинга |

Порты опубликованы на всех интерфейсах, поэтому сервисы видны из локальной сети. Если нужен доступ только с самого сервера, укажите в `monitoring/docker-compose.yml` префикс `127.0.0.1`, например `127.0.0.1:3001:3001`.

## Первичная настройка

Для настройки нужен токен запуска, это официальный рекомендуемый путь настройки. Токен нужно найти в логах контейнера, команда в консоли:

```bash
docker logs portainer
```

В ответе будет строка содержащая `setup_token=XXXXXXXXXXXXXXX`. Скопируйте токен, он понадобится для настройки.

Перейдите на страницу `http://<адрес сервера>:9000/portainer` — путь обязателен: в `monitoring/docker-compose.yml` задан `--base-url /portainer`. Откроется панель для первичной настройки.

Введите данные для администратора (логин, дважды пароль). Введите токен, который был скопирован на прошлый шаг, и нажмите `Create user`.
Далее откроется список серверов.
![Список серверов Portainer с единственной записью Primary](./img/portainer-all.png)

Нажмите строку с текущим сервером `Primary`. 
Откроется дашборд с описанием сервера. В левой панели видны вкладки, которые отвечают за интересующие разделы `Docker`, такие как Стеки, Контейнеры, образы, Сети, Тома и проч.

![Дашборд Portainer: вкладки Docker в левой панели](./img/portainer-dashboard.png)

Стеки и сервисы в Portainer не создавайте: изменения в нём не версионируются и настраиваются хуже, чем файлами compose.

С типовыми проблемами разбирайтесь по официальной документации: https://docs.portainer.io/user/home.

## `uptime_kuma` (Uptime Kuma)

Сервис `uptime_kuma` в `monitoring/docker-compose.yml`, контейнер `uptime-kuma`, панель доступна на `http://<адрес-сервера>:3001`.

Логи:

```bash
docker logs -f uptime-kuma
```

### Первичная настройка

При первом запуске выберите SQLite, создайте администратора. В разделе `Settings → General` заполните:

- `Primary Base URL` — `http://<адрес-сервера>:3001/` (используется в ссылках на status page и в уведомлениях);
- часовой пояс отображения;
- `Trust Proxy` оставьте выключенным — обратного прокси пока нет;
- интервал проверки по умолчанию 60 секунд, количество повторов для новых мониторов 1;
- `Clear Data older than 90 days`, иначе база SQLite будет расти без ограничений.

Встроенную авторизацию (`Disable Auth`) не включайте: Caddy и authentik пока не используются, и панель была бы доступна любому, кто дотянется до порта 3001.

### Базовые мониторы

Цели указываются именами сервисов из `docker-compose.yml` (корневой стек), а не из этого файла.

| Имя монитора | Сервис в compose | Тип | Цель |
| --- | --- | --- | --- |
| control_plane | `control_plane` | HTTP(S) | `http://control_plane:8000/health/ready` |
| n8n | `n8n` | HTTP(S) | `http://n8n:5678/healthz` |
| authentik | `authentik_server` | HTTP(S) | `http://authentik_server:9000/health/ready/` |
| relay | `relay_server` | HTTP(S) | `http://relay_server:8080/ready` |
| minio | `minio` | HTTP(S) | `http://minio:9000/minio/health/ready` |
| postgres | `postgres` | Port | `postgres:5432` |
| headscale | `headscale` | Port | `headscale:8080` |
| docker-host | хост | HTTP(S) | `http://host.docker.internal/` (Caddy на хосте) |

Имена `control_plane`, `authentik_server`, `relay_server` резолвятся внутри общей сети `lab-network`: `uptime_kuma`, `grafana` и `prometheus` подключены к ней же, поэтому недоступные снаружи адреса работать будут. `host.docker.internal` в `uptime_kuma` указывает на сам хост — им проверяются хостовые порты, в том числе Caddy на 80.

### Где лежат данные

База SQLite в `volumes/uptime-kuma-data`, каталог создаётся скриптом `scripts/setup-volumes.sh`. Резервная копия — обычная копия каталога.
