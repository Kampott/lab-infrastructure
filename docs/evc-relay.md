# Obsidian Relay

Совместная работа в Obsidian: плагин `evc-team-relay` подключается к `control_plane`, правки расшаренных папок синхронизирует `relay_server`. Остальное хранилище остаётся приватным. Переменные `.env`: `control_plane__domain`, `relay__domain`, `control_plane__bootstrap_admin_email`, `control_plane__bootstrap_admin_password`, `control_plane__relay_private_key`, `control_plane__cors_allowed_origins`.

## Состав

| Компонент | Роль |
|---|---|
| `control_plane` | пользователи и вход, выдача JWT, shares и участники, приглашения, админка `/admin-ui` |
| `relay_server` | WebSocket-синхронизация документов (CRDT), проверка JWT открытым ключом control-plane |
| `minio` | бакет `relay`: содержимое документов и вложений |
| `caddy` | TLS для `https://<control_plane__domain>` и `wss://<relay__domain>` |

Вход устроен так: плагин отправляет email и пароль в `POST /auth/login` control-plane и получает JWT, затем открывает WebSocket к relay. Relay проверяет подпись токена ключом из `GET /keys/public`. Адрес relay клиенту вводить не нужно: плагин берёт его из `GET /server/info` (поле `relay_url`).

## Проверка стека

```
docker compose ps control_plane relay_server minio
curl -k https://evc-control.localtest.me/health
curl -k https://evc-control.localtest.me/server/info
curl -k https://evc-relay.localtest.me/ready
curl -k https://evc-control.localtest.me/keys/public
```

Ожидаемый результат:

- `/health` → `{"ok":true}`;
- `/server/info` → JSON, в котором `relay_url` равно `wss://evc-relay.localtest.me`;
- `/ready` → HTTP 200; у relay нет `/health`, только `/ready`;
- `/keys/public` → `key_id` и `public_key`, совпадающие с блоком `[[auth]]` в `services/relay/relay.toml`.

Локально домены строятся от `caddy__base_domain=localtest.me`. На сервере те же команды выполняются с реальными доменами без `-k`.

## Доверие сертификату

В локальном режиме `caddy` использует внутренний CA. `curl -k` проверку сертификата пропускает, Obsidian — нет, поэтому без этого шага плагин не подключится.

1. Импортируйте `volumes/caddy-data/caddy/pki/authorities/local/root.crt` в доверенные корневые сертификаты ОС (Windows: «Управление сертификатами» → «Доверенные корневые центры сертификации»).
2. Полностью закройте и снова запустите Obsidian: хранилище сертификатов читается при старте процесса.

Устройство локального CA описано в [docs/deployment.md](deployment.md). На сервере используется Let's Encrypt, отдельного шага не требуется. На мобильных устройствах доверие локальному CA настраивается средствами ОС.

## Администратор

### Первый вход

Bootstrap-администратор создаётся при старте `control_plane` из `control_plane__bootstrap_admin_email` и `control_plane__bootstrap_admin_password`, но только если таблица пользователей пуста. Если стек уже запускался, изменение этих переменных ничего не даст: пароль меняется в админке.

Админка: `https://evc-control.localtest.me/admin-ui/`; корень control-plane перенаправляет туда же. Вход — email и пароль. В `env.example` пароль bootstrap-администратора равен `super-secret-pass`, его нужно сменить сразу после первого входа.

### Пользователи

Users → Create New User: email, пароль, признаки `Admin privileges` и `Active account`. Самостоятельной регистрации нет: пользователь появляется либо так, либо при принятии приглашения на share.

### Shares

Раздел Shares показывает расшаренные папки, владельца, участников и роли. Роли: `viewer` (чтение) и `editor` (правка). Видимость: `private` (только участники), `public` (любой с ссылкой), `protected` (нужен пароль).

### Ограничение: 2FA

В админке есть TOTP (`/admin-ui/login/2fa`), в плагине Obsidian его нет. Если включить 2FA аккаунту, который используется в Obsidian, вход из плагина перестанет работать. Для таких аккаунтов 2FA не включайте.

## Установка плагина

Плагин лежит в `services-client/obsidian-relay/evc-team-relay/`: id `evc-team-relay`, версия 1.1.41, минимальная версия Obsidian 1.8.7.

1. Скопируйте папку `evc-team-relay` в `<хранилище>/.obsidian/plugins/`.
2. В Obsidian: Настройки → Сторонние плагины → выключите ограниченный режим → Управление плагинами → включите `EVC Team Relay`.

`data.json` создаётся `scripts/render.sh` из `data.json.template` и содержит адрес control-plane. При обновлении плагина не перезаписывайте этот файл: в нём хранятся настройки серверов и подключённые папки. Копируйте только `main.js`, `manifest.json` и `styles.css`.

## Подключение к серверу

Настройки плагина → `+ Add Server`:

| Поле | Значение |
|---|---|
| `Control Plane URL` | `https://evc-control.localtest.me` |
| `Server Name` | пусто — подставится `server_name` из control-plane |
| `Relay Server URL` | пусто — подставится `relay_url` из `/server/info` |

Схема обязательна; в `Relay Server URL` допустимы только `ws://` и `wss://`. Нажмите `Test`: плагин проверяет `/health` и `/server/info`. При успехе откроется окно `Relay on-premise login` — введите email и пароль пользователя, созданного администратором.

Если `data.json` уже содержит сервер, шаг `+ Add Server` не нужен: проверьте адрес, нажмите `Test` и войдите.

## Совместная работа

1. Правый клик по папке в проводнике Obsidian → `Relay: share folder` → выберите сервер → `Create share`.
2. `Relay: share settings` → `Members`: добавьте существующего пользователя по email и выберите роль `viewer` или `editor`.
3. `Invite Links` → `Create Invite` → `Copy Link`. Ссылка ведёт на `https://<control_plane__domain>/invite/<token>`: приглашённый входит или создаёт аккаунт и нажимает `Join Share`.

Почта по умолчанию выключена (`email_worker__enabled=false`), поэтому письма-приглашения и письма для сброса пароля не отправляются — ссылку передавайте вручную.

## Второе устройство

Настройки → `Relay Servers` → `Shares` → выберите сервер и share → `Connect to local folder` → укажите папку. Плагин не подключает папку автоматически, если такого пути ещё нет в хранилище.

## Проверка

- откройте один документ из расшаренной папки в двух окнах Obsidian или на двух устройствах;
- правка в одном окне появляется в другом, видны курсоры участников;
- файл появился на диске у второго участника;
- `docker compose logs relay_server` не содержит ошибок авторизации.

## Обслуживание

### Ключи relay

`control_plane` подписывает токены ключом из `control_plane__relay_private_key`, `relay_server` проверяет подпись открытым ключом из блока `[[auth]]` файла `services/relay/relay.toml`. Файл собирается из `relay.toml.template`.

При смене ключа:

1. сгенерируйте закрытый ключ и запишите его в `.env` как `control_plane__relay_private_key`;
2. перезапустите `control_plane` и получите открытый ключ: `curl -k https://<control_plane__domain>/keys/public`;
3. замените `public_key` (при необходимости и `key_id`) в `services/relay/relay.toml.template`;
4. выполните `bash scripts/render.sh`;
5. пересоздайте relay: `docker compose up -d --force-recreate relay_server` с теми же `-f`, что и запуск стека.

Генерация ключа описана в [docs/deployment.md](deployment.md), раздел «Ключевая пара relay».

### Резервное копирование

- `volumes/relay-server` — данные relay;
- `volumes/control-plane-uploads` — загруженные файлы;
- база `postgres` — пользователи, shares, приглашения;
- `volumes/minio` — бакет `relay`.

Без базы control-plane восстанавливаются документы, но не доступы.

## Диагностика

| Симптом | Причина | Действие |
|---|---|---|
| `Test` падает с TLS-ошибкой | Obsidian не доверяет локальному CA | импортировать `root.crt`, перезапустить Obsidian |
| `Test` падает с сетевой ошибкой | неверный `Control Plane URL` или стек не запущен | проверить `/health`, наличие схемы `https://` |
| `Test` проходит, вход отклонён | пользователя нет или неверный пароль | создать пользователя в админке |
| Вход отклонён при верном пароле | у аккаунта включена 2FA | отключить TOTP для этого аккаунта |
| После входа пусто в Shares | папка не расшарена или нет членства | `Relay: share folder` либо добавить в `Members` |
| `relay_url` в `/server/info` не тот | не задан `RELAY_PUBLIC_URL` или контейнер не пересоздан | проверить `docker-compose.yml`, пересоздать `control_plane` |
| Приглашение не приходит на почту | `email_worker__enabled=false` | копировать ссылку через `Copy Link` |
| Плагин показывает `cp.tr.entire.vc` | нет `data.json` — не выполнен `render.sh` | выполнить `bash scripts/render.sh` или добавить сервер вручную |

## Ограничения

- **2FA**: плагин не поддерживает TOTP, см. раздел «Администратор».
- **CORS**: по умолчанию `control_plane__cors_allowed_origins=*`. Если значение сужается, в список нужно включить origin Obsidian `app://obsidian.md`.
- **Публикация**: `relay_server` доступен через `caddy` по `wss://<relay__domain>`. Upstream не рекомендует выставлять relay в публичный интернет; при размещении на сервере ограничьте доступ сетевыми средствами.
- **Лицензия**: upstream требует лицензию при числе участников больше трёх. В этом стеке биллинг выключен (`BILLING_ENABLED` не задан) и технической проверки нет; соблюдение условий лицензии остаётся на администраторе.