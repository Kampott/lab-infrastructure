# Развёртывание

Два режима отличаются подключаемыми файлами compose и поведением `caddy`:

| Режим | Файлы | Сертификаты TLS |
|---|---|---|
| локальный (разработка) | `docker-compose.yml` + `docker-compose.local.yml` | внутренний центр сертификации `caddy` (`tls internal`) |
| сервер (публичный домен) | `docker-compose.yml` + `docker-compose.prod.yml` | Let's Encrypt, выпуск и продление средствами `caddy` |

Переход между режимами — смена ключа `-f`:

| Режим | `caddy__tls_directive` | `caddy__acme_email` |
|---|---|---|
| локальный | `"tls internal"` | не требуется |
| сервер | пустое значение (`caddy` переходит в режим automatic HTTPS) | адрес почты для уведомлений Let's Encrypt |

Значения подставляет `scripts/render.sh` в `Caddyfile.template`.

## Локальный запуск

1. Склонируйте репозиторий с подмодулями и скопируйте `env.example` в `.env` в корне: домены всех сервисов заданы от `caddy__base_domain`, значения секретов — заготовки под замену.
2. Сформируйте конфигурацию: `bash scripts/render.sh` (Caddyfile, relay.toml, конфигурации headscale и headplane, blueprint'ы authentik).
3. Запустите стек из корня репозитория:

   ```
   docker compose -f docker-compose.yml -f docker-compose.local.yml up -d --build
   ```

   Все сервисы стартуют одновременно: база данных, хранилище S3, control-plane с фоновыми обработчиками (включая подготовительное обновление схемы базы данных), relay-сервер и остальные компоненты. Промежуточные запуски не требуются.

Маршрутизация для локальной разработки не нужна: домен `*.localtest.me` указывает на `127.0.0.1`. Иной базовый домен потребует записей в файл hosts (субдомены → `127.0.0.1`); на сервере вместо этого требуются публичные DNS-записи.

### Доверие локальным сертификатам

`caddy` создаёт внутренний центр сертификации, каталог `volumes/caddy-data/caddy/pki/authorities/local/`:

- `root.crt` и `root.key` — корневой сертификат центра;
- `intermediate.crt` — промежуточный сертификат;
- `certificates/local/<домен>.crt/` — сертификат каждого домена.

Для работы в браузере импортируйте `root.crt` в системное хранилище (Windows: «Управление сертификатами» → «Доверенные корневые центры сертификации») либо проверяйте командой `curl -k`, которая пропускает проверку сертификата.

Каталог с корневым сертификатом подключён во все контейнеры одинаково: `./volumes/caddy-data/caddy/pki/authorities/local:/etc/ssl/certs/caddy-local:ro`. Способы доверия для каждого сервиса:

- **headscale** — клиент на Go не всегда учитывает системное хранилище: `SSL_CERT_FILE=/etc/ssl/certs/caddy-local/root.crt` заменяет системные корни, поэтому подходит, пока весь исходящий TLS идёт в локальный `caddy`;
- **headplane** — Node не обрабатывает `SSL_CERT_FILE`, используется `NODE_EXTRA_CA_CERTS=/etc/ssl/certs/caddy-local/root.crt`, системные корни сохраняются;
- **vaultwarden** — rustls поверх rustls-native-certs: `SSL_CERT_DIR=/etc/ssl/certs:/etc/ssl/certs/caddy-local`, список каталогов через двоеточие, первым идёт системный, чтобы публичные корни оставались доверенными. `SSL_CERT_FILE` здесь использовать нельзя: он заменил бы всю цепочку и прервал бы исходящие запросы в интернет (иконки сайтов).

`depends_on: caddy` нужна только headplane и headscale: `caddy` ожидает vaultwarden, обратная зависимость создала бы цикл. Корни сертификатов читаются при первом обращении к authentik, то есть после старта `caddy`.

## Режим сервера

До запуска требуются публичные DNS-записи для доменов сервисов и открытые порты 80 и 443 (Let's Encrypt проверяет владение доменом запросом HTTP-01). Элементы внутреннего центра сертификации — подключаемый каталог с `root.crt`, записи `extra_hosts`, переменные `SSL_CERT_FILE`, `SSL_CERT_DIR` и `NODE_EXTRA_CA_CERTS` — вынесены в `docker-compose.local.yml` и в прод-конфигурацию не входят.

Особенность: headscale, headplane и vaultwarden обращаются к authentik по его доменному имени. Чтобы не зависеть от возврата через NAT (NAT loopback, hairpin), прод-оверлей `docker-compose.prod.yml` направляет `${authentik__domain}` на `host-gateway`: запрос идёт напрямую в `caddy` того же узла, имя хоста и сертификат Let's Encrypt остаются прежними, поэтому issuer в discovery-документе совпадает с указанным в конфигурации headscale.

На сервер с пустой базой данных развёртывание выполняется в один этап: ожидать выдачи секретов от authentik не требуется — учётные записи клиентов SSO authentik создаёт при первом запуске, а их секреты определяются заранее в `.env`.

### Обязательные переменные `.env`

- `caddy__base_domain`, `caddy__tls_directive=` (пусто, на сервере применяется Let's Encrypt), `caddy__acme_email`;
- `*__domain` для всех сервисов: authentik, headscale, headplane, n8n, vaultwarden, control_plane, relay, landing, approve, gitlab, clearml;
- базы данных и authentik: `postgres__postgres_password`, `authentik_postgres__postgres_password`, `authentik__secret_key`;
- OIDC: `headscale__oidc_client_id`, `headscale__oidc_client_secret`, `headplane__oidc_client_secret`, `headplane__cookie_secret`, `gitlab__oidc_client_secret`, `clearml__oidc_client_secret`;
- автоматизация управления доступами (см. [docs/n8n.md](n8n.md)): `approve__domain`, `pachca__api_token`, `authentik__leader_group_uuid`, `authentik__outpost_token`, `authentik__api_token`, `vaultwarden__admin_token`, `vaultwarden__admin_email`, `vaultwarden__master_password`, `vaultwarden__api_client_id`, `vaultwarden__api_client_secret`.

На сервере `.env` перезаписывается целиком из GitHub-секрета `ENV_FILE` (см. `.github/workflows/cd.yml`): нужные строки добавляются именно туда.

### Секреты OIDC задаются до запуска

`headscale__oidc_client_secret`, `headplane__oidc_client_secret`, `vaultwarden__oidc_client_secret`, `nas__oidc_client_secret`, `gitlab__oidc_client_secret`, `clearml__oidc_client_secret` — секреты клиентов OIDC, которые authentik не выдаёт. Значения указываются непосредственно в blueprints (файлы формируются из `.env`), и при первом запуске worker создаёт клиентов именно с ними. Укажите значения в `.env` до первого `docker compose up`: перенесите строки из локального `.env` либо сгенерируйте новые (`openssl rand -hex 32`).

### Первый запуск

```
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

- authentik создаёт поставщиков OIDC на основе blueprints, их секреты совпадают с значениями в `.env`;
- headscale запускается и при отсутствии настроенного OIDC (`only_start_if_oidc_is_available: false`);
- первый вошедший в authentik получает права администратора;
- первый вошедший в headplane через «Sign in with OIDC» становится владельцем headscale.

Пустые секреты OIDC в `.env` приводят к отклонению входа через SSO; для восстановления синхронно обновите клиентов в authentik (Приложения → Поставщики → `headplane`/`headscale`/`vaultwarden`), значения в `.env` и конфигурационные файлы.

### Ключ API headplane

`headplane__api_key` выдаёт headscale, поэтому до запуска контейнера его получить невозможно. После `up`:

```
docker compose exec headscale headscale apikeys create --expiration 365d
```

Вывод впишите в `.env` (`headplane__api_key`), затем выполните `bash scripts/render.sh` и пересоздайте контейнер headplane: `docker compose up -d --force-recreate headplane`. Файл конфигурации подключён как bind-mount, поэтому без пересоздания контейнер читает прежний ключ.

### Одноразовые секреты автоматизации управления доступами

Схему таблиц `access_requests`/`access_audit` и представление `v_pending_approvals` создаёт разовый сервис `access_db_init` (скрипты `services/n8n/sql/001_*.sql`, `002_*.sql`) при первом `up`. Дальше требуются ключи, которые authentik и vaultwarden выдают только после первого запуска:

1. Первый вход в authentik (bootstrap из `.env` либо первый зарегистрировавшийся).
2. UUID группы `leader` (см. «Извлечение leader group uuid») → в `.env` как `authentik__leader_group_uuid`.
3. API-токен authentik для n8n:
   `docker compose exec -T authentik_server ak shell -c "from authentik.core.models import Token, User; print(Token.objects.create(identifier='lab-n8n-api', user=User.objects.get(username='akadmin'), intent='api', expiring=False).key)"`
   → в `.env` как `authentik__api_token`.
4. Токен outpost `lab-approve-outpost` (outpost — выносной компонент authentik, принимающий запросы под своим доменом; создаётся blueprint'ом на первом старте; см. «Получение outpost token») → в `.env` как `authentik__outpost_token`.
5. Vaultwarden: зарегистрируйте администраторский аккаунт на `https://${vaultwarden__domain}`, создайте организацию `lab` и коллекции `cred-obsidian`, `cred-github`, `cred-nas`, `cred-s3`, `cred-clearml`; в интерфейсе (Settings → Security → Keys) возьмите `vaultwarden__api_client_id` и `vaultwarden__api_client_secret`; в `.env` также укажите `vaultwarden__admin_email`, `vaultwarden__master_password` (данные администраторского аккаунта) и `vaultwarden__admin_token` (произвольная строка, например `openssl rand -hex 32`).
6. Скопируйте uuid коллекций в `services/n8n/catalog.json` (поле `vaultwarden_collection_uuid`; значение из адресной строки коллекции после `collectionId=`).

После заполнения выполните `bash scripts/render.sh` (если менялись шаблонные переменные) и перезапустите стек командой раздела «Первый запуск».

#### Извлечение leader group uuid

```
docker compose exec -T authentik_postgres psql -U authentik -d authentik -c "select group_uuid, name from authentik_core_group where name='leader';"
```

Извлечённый uuid впишите в `.env` как `authentik__leader_group_uuid`.

#### Получение outpost token

```
docker compose exec -T authentik_postgres psql -U authentik -d authentik -t -A -c "select t.key from authentik_outposts_outpost o join authentik_core_user u on u.username = 'ak-outpost-' || replace(o.uuid::text,'-','') join authentik_core_token t on t.user_id = u.id where o.name='lab-approve-outpost' and t.intent='api';"
```

Результат впишите в `.env` как `authentik__outpost_token` (используется контейнером `authentik_proxy`), затем выполните `docker compose up -d authentik_proxy`.

Для LDAP-outpost DSM запрос тот же с `o.name='lab-ldap-outpost'`:

```
docker compose exec -T authentik_postgres psql -U authentik -d authentik -t -A -c "select t.key from authentik_outposts_outpost o join authentik_core_user u on u.username = 'ak-outpost-' || replace(o.uuid::text,'-','') join authentik_core_token t on t.user_id = u.id where o.name='lab-ldap-outpost' and t.intent='api';"
```

Результат → `authentik__ldap_outpost_token` в `.env`, затем `docker compose up -d authentik_ldap`.

### Проверка после развёртывания

- `h.<домен>` → вход в headscale через браузер (authentik);
- `h.<домен>/admin` → «Sign in with OIDC»;
- работоспособная консоль headplane (пользователи, узлы) подтверждает корректность ключа API.

## Обновление конфигурации после правки шаблонов

`scripts/render.sh` перезаписывает Caddyfile, relay.toml, конфигурации headscale и headplane и blueprint'ы authentik. Эти файлы подключены к контейнерам как bind-mount, поэтому изменение содержимого не доходит до работающего контейнера: compose не пересоздаёт сервисы, описание которых не изменилось, а подключённый файл остаётся прежним. После правки шаблонов контейнеры пересоздаются:

```
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --force-recreate caddy relay_server headscale headplane authentik_server authentik_worker
```

То же выполняет развёртывание: шаг в `.github/workflows/cd.yml` пересоздаёт эти сервисы после `scripts/render.sh`. Без пересоздания headscale продолжает работать с прежним `config.yaml` (например, без секции `oidc`) и переходит на CLI-аутентификацию, а authentik не применяет обновлённые blueprint'ы.

## Ключевая пара relay

- в `.env` по умолчанию присутствует тестовая ключевая пара (`control_plane__relay_private_key`), согласованная с `services/relay/relay.toml.template`;
- для собственной пары сгенерируйте закрытый ключ:

  ```
  docker run --rm alpine sh -c "apk add --no-cache openssl >/dev/null && openssl genpkey -algorithm ED25519 | base64 -w0"
  ```

  и впишите результат в `.env` как `control_plane__relay_private_key`. После запуска получите соответствующий открытый ключ командой `curl -k https://cp.<домен>/keys/public` и замените им значение `public_key` в `services/relay/relay.toml.template` (вместе с ним при необходимости и `key_id`).


## Деплой в WSL (dev)

`push dev` → CI → `workflow_run` → `Deploy (local PC)` → SSH в WSL
→ `/home/deploy/lab-infrastructure-deploy`. Submodule-логика убрана:
каталоги `selfhosted-test/` и `services/labid-landing/` уже в репозитории.
`.env` на ПК локальный и не перезаписывается из GitHub.
ACL Tailscale не менялся.