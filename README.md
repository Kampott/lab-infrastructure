# lab-platform

## Описание

Стек инфраструктурных сервисов лаборатории на базе Docker с единой точкой входа и SSO. Развёртывание стека выполняется одной командой через Docker Compose.

## Архитектура

Единственной точкой входа (Ingress) для внешнего трафика является реверс-прокси Caddy: он терминирует TLS и маршрутизирует запросы по доменам сервисов. Остальные сервисы работают внутри внутренней сети Docker `lab-network`. Исключения — служебные порты, публикуемые на хост: 389 (LDAP), 8000/udp (headscale) и 8000/tcp (sftp_proxy).

Состав стека:

| Контейнер | Назначение | Порты |
|---|---|---|
| `caddy` | реверс-прокси, терминация TLS | 80, 443 |
| `authentik_server`, `authentik_worker` | сервер и обработчик SSO, каталог пользователей | — |
| `authentik_postgres`, `authentik_redis` | хранилища authentik | — |
| `authentik_proxy` | outpost SSO-шлюза для `n8n` | — |
| `authentik_ldap` | LDAP-outpost для каталога Synology DSM | 389 |
| `control_plane` | управление доступом к relay: аутентификация клиентов, ключи | — |
| `email_worker`, `lifecycle_worker`, `listmonk_sync_worker`, `webhook_worker` | фоновые обработчики `control_plane` | — |
| `relay_server` | сервер синхронизации документов | — |
| `headscale` | VPN-сервер (Tailscale) | 8000/udp |
| `headplane` | консоль администратора headscale | — |
| `n8n` | автоматизация управления доступами на базе n8n | — |
| `vaultwarden` | менеджер паролей | — |
| `landing` | веб-страница проекта | — |
| `sftp_proxy` | приём файлов на NAS по SFTP | 8000/tcp |
| `postgres`, `minio`, `minio_init` | база данных платформы, хранилище relay | — |
| `access_db_init` | создание схемы таблиц автоматизации управления доступами | — |

Подробный состав, схема сети и структура репозитория: [docs/architecture.md](docs/architecture.md).

Мониторинг — отдельный стек `monitoring/`, доступный по портам хоста: Portainer 9000 (http) и 9443 (https), Prometheus 9090, Grafana 3003, Uptime Kuma 3001.

## Конфигурация окружения

Скопируйте `env.example` в `.env` в корне репозитория.

Базовый домен `caddy__base_domain` определяет адреса всех сервисов: значение каждой переменной `<сервис>__domain` строится от него. Для корректной работы SSO бэкенд-сервисы используют переменную `authentik__domain` для внутренней верификации токенов и перенаправления на единый шлюз аутентификации.

## Быстрый запуск

1. Клонирование репозитория вместе с подмодулями:

   ```
   git clone --recurse-submodules https://github.com/Kampott/lab-platform.git
   cd lab-platform
   ```

2. Создание файла конфигурации:

   ```
   cp env.example .env
   ```

3. Генерация конфигурационных файлов (`Caddyfile`, `relay.toml`, конфигурация headscale и headplane, blueprint'ы authentik):

   ```
   bash scripts/render.sh
   ```

4. Запуск стека:

   ```
   docker compose -f docker-compose.yml -f docker-compose.local.yml up -d --build
   ```

Развёртывание на сервере, выпуск сертификатов Let's Encrypt и список обязательных переменных: [docs/deployment.md](docs/deployment.md).

## Документация

| Файл |
|---|
| [docs/architecture.md](docs/architecture.md) |
| [docs/deployment.md](docs/deployment.md) |
| [docs/sso.md](docs/sso.md) |
| [docs/nas.md](docs/nas.md) |
| [docs/n8n.md](docs/n8n.md) |
| [monitoring/README.md](monitoring/README.md) |
| [docs/evc-relay.md](docs/evc-relay.md) |
