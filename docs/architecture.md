# Архитектура

Развёртывание стека выполняется одной командой через Docker Compose в сети `lab-network`. Сервисы обращаются друг к другу по внутренним именам контейнеров. Единственной точкой входа для внешнего трафика является реверс-прокси `caddy`.

## Маршрутизация

`caddy` принимает внешние запросы по доменам сервисов и передаёт их внутри сети `lab-network`:

| Домен | Направление |
|---|---|
| `auth.<домен>` | authentik |
| `<домен landing>` | `landing` |
| `vw.<домен>` | `vaultwarden` |
| `h.<домен>` | `headscale`, консоль `headplane` в `/admin` |
| `evc-relay.<домен>` | `relay_server` |
| `evc-control.<домен>` | `control_plane` |
| `authentik-approve.<домен>` | `authentik_proxy` → `n8n` |
| `n.<домен>` | Synology DSM |
| `sftp.<домен>:8000` | `sftp_proxy` → DSM, порт 22 |
| `gitlab.<домен>`, `cml.<домен>` | сервер selfhosted-test (см. [docs/sso.md](sso.md)) |
| `s3.n.<домен>` | MinIO (S3) на NAS, порт 9000 |

Доступ к интерфейсу `n8n` защищён outpost'ом `authentik_proxy`: `caddy` передаёт запрос outpost'у, outpost проверяет сессию authentik и направляет запрос в `n8n:5678` с заголовками пользователя (`X-Authentik-Email`, `X-Authentik-Uid`, `X-Authentik-Username`, `X-Authentik-Groups`).

## Сервисы

| Контейнер | Назначение | Порты хоста |
|---|---|---|
| `caddy` | реверс-прокси, терминация TLS, выпуск и продление сертификатов Let's Encrypt | 80, 443 |
| `authentik_server`, `authentik_worker`, `authentik_postgres`, `authentik_redis` | SSO, каталог пользователей и групп, применение blueprint'ов | — |
| `authentik_proxy` | outpost SSO-шлюза для `n8n` (домен `approve__domain`) | — |
| `authentik_ldap` | LDAP-outpost, каталог для Synology DSM | 389, только сети лабы |
| `control_plane` | управление доступом к relay: аутентификация клиентов, права, ключи | — |
| `email_worker`, `lifecycle_worker`, `listmonk_sync_worker`, `webhook_worker` | фоновые обработчики `control_plane` | — |
| `control_plane_migrate` | разовые миграции схемы `control_plane` при старте | — |
| `relay_server` | сервер синхронизации документов Relay (CRDT) | — |
| `headscale` | VPN-сервер, совместимый с Tailscale | 8000/udp |
| `headplane` | консоль администратора headscale | — |
| `n8n` | автоматизация управления доступами на базе n8n | — |
| `vaultwarden` | менеджер паролей | — |
| `landing` | веб-страница проекта | — |
| `sftp_proxy` | приём файлов на NAS по SFTP | 8000/tcp |
| `postgres`, `minio`, `minio_init` | база данных платформы, хранилище relay (S3) | — |
| `access_db_init` | разовое создание схемы таблиц автоматизации управления доступами | — |

Мониторинг развёртывается отдельным стеком `monitoring/`: Portainer, Prometheus, Grafana, Uptime Kuma. Доступ по портам хоста — Portainer 9000 (http) и 9443 (https), Prometheus 9090, Grafana 3003, Uptime Kuma 3001. Запуск из корня репозитория после основного набора:

```
docker compose --env-file .env -f monitoring/docker-compose.yml up -d grafana prometheus
```

Состав и порядок запуска — в [monitoring/README.md](../monitoring/README.md).

## Структура репозитория

- `services/` — сервисы основного стека: caddy, control-plane, relay, n8n, vaultwarden, authentik, headscale (вместе с headplane), backup;
- `services/labid-landing/` и `selfhosted-test/` — подмодули (ветки отслеживания заданы в `.gitmodules`); остальные каталоги `services/` — обычные файлы этого репозитория;
- `monitoring/` — стек мониторинга со своим файлом compose;
- `services-outside/` — внешние наборы сервисов (S3);
- `services-client/` — сервисы на стороне клиента (плагин obsidian-relay);
- `scripts/render.sh` — подставляет значения из `.env` в шаблоны (Caddyfile, relay.toml, конфигурации headscale и headplane, blueprint'ы authentik) по схеме именования `<сервис>__<параметр>`;
- `scripts/check-sso.py` — проверка входа в vaultwarden через authentik;
- `scripts/setup-volumes.sh` — создание каталогов данных и назначение им владельцев;
- `services/n8n/` — автоматизация управления доступами: workflow-файлы (`workflows/`), каталог ресурсов (`catalog.json`), схема БД (`sql/`), генератор workflow (`scripts/gen_workflows.py`).

Клонирование с подмодулями:

```
git clone --recurse-submodules https://github.com/Kampott/lab-platform.git
```

Для уже склонированного репозитория: `git submodule update --init --recursive`, обновление до последних коммитов отслеживаемых веток: `git submodule update --remote --recursive`.
