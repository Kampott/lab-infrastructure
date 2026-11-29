# Selfhosted Test

Самостоятельно размещённые сервисы в Docker для тестирования. Каждый сервис — в отдельной папке, запускается из неё: `docker compose up -d`, без общего стека.

## Сервисы и порты

| Сервис | Папка | UI | API | Порты хоста | Что это |
|--------|-------|----|-----|-------------|---------|
| Flowise | `flowise/` | [http://localhost:3002](http://localhost:3002) | [http://localhost:3002/api/v1](http://localhost:3002/api/v1) | **3002** | AI-рабочие процессы (RAG, агенты) |
| Uptime Kuma | `uptime-kuma/` | [http://localhost:3001](http://localhost:3001) | — | **3001** | Мониторинг доступности сервисов |
| Authentik | `authentik/` | [http://localhost:9000](http://localhost:9000) | [http://localhost:9000/api/v3](http://localhost:9000/api/v3) | **9000** (http), 9443 (https) | SSO/OIDC identity provider |
| GitLab | `gitlab/` | [http://localhost:8080](http://localhost:8080) | [http://localhost:8080/api/v4](http://localhost:8080/api/v4) | **8080** (http), 8443 (https), 8022 (ssh) | Git-репозитории + CI/CD |
| ClearML | `clearml/` | [http://localhost:8081](http://localhost:8081) | [http://localhost:8008](http://localhost:8008) | **8081** (web), 8008 (api), 8082 (files) | MLOps: эксперименты, пайплайны |
| Forgejo | `forgejo/` | [http://localhost:13000](http://localhost:13000) | [http://localhost:13000/api/v1](http://localhost:13000/api/v1) | **13000** (web), 8023 (ssh) | Self-hosted GitHub-аналог |

Порты не пересекаются между сервисами.

## Быстрый старт

Из папки нужного сервиса выполнить:

```powershell
docker compose up -d
```

`Authentik` и `GitLab` требуют настройки секретов — скопируйте `.env.example` в `.env`:

```powershell
Copy-Item .env.example .env
```

## Доступы по умолчанию (только для тестов!)

| Сервис | Логин | Пароль |
|--------|-------|--------|
| Flowise | `flowise` | `flowise-test-password` |
| GitLab root | `root` | `gitlab-test-password` |
| Authentik | создаётся в UI при первом входе | — |

## Требования

- Docker Desktop (Docker Engine 20.10+, Docker Compose v2+)
- RAM: GitLab ~4 ГБ, ClearML ~3 ГБ. Выделите Docker Desktop минимум 8 ГБ (Settings → Resources → Memory)

## Мониторинг сервисов через Uptime Kuma

Все сервисы публикуют порты на хосте, поэтому Uptime Kuma мониторит их по адресу
`host.docker.internal:<port>` (для этого в compose контейнера добавлен `extra_hosts: host.docker.internal:host-gateway`).

## Очистка

Остановить и удалить сервис вместе с данными:

```powershell
docker compose down -v
```
