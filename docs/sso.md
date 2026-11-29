# Вход через SSO

Вход во все сервисы проходит через authentik. Для каждого сервиса отдельный blueprint в `services/authentik/blueprints/` создаёт поставщика OIDC, приложение, группу доступа и политику; `scripts/render.sh` собирает blueprint'ы из `.env`.

Общее правило пропуска — политика вида `request.user.is_superuser or ak_is_group_member(request.user, name="<группа>")`. `is_superuser` в authentik означает членство в группе с признаком суперпользователя (по умолчанию — `authentik Admins`); поле пользователя не проверяется, поэтому администраторы authentik проходят везде без отдельного членства. Пользователь вне группы получает отказ «Request has been denied».

Группы ролей и доступов (`role-admin`, `role-lead`, `role-staff`, `role-student`, `access-obsidian`, `access-gitlab`, `access-vaultwarden`, `access-plane`, `access-headscale`, `access-rndhub`, `access-github`, `access-nas`, `access-s3`, `access-clearml`) создаёт blueprint `services/authentik/blueprints/approval-groups.yaml` при первом запуске worker; вручную добавлять их не требуется.

## Vaultwarden

Вход в vaultwarden возможен только через authentik: в `docker-compose.yml` заданы `SSO_ENABLED=true`, `SSO_ONLY=true` и `SIGNUPS_ALLOWED=false`. Учётную запись создаётся заранее: запись, создаваемая vaultwarden автоматически при первом входе, не содержит мастер-пароля и не открывает доступ. Порядок действий — в [services/vaultwarden/README.md](../services/vaultwarden/README.md).

Blueprint `vaultwarden-oidc.yaml` создаёт:

- поставщик OIDC `vaultwarden` и приложение с адресом обратного перехода `https://<домен vaultwarden>/identity/connect/oidc-signin` (строгое совпадение адреса);
- отдельное сопоставление области `email` с `email_verified: true` — со встроенным сопоставлением authentik вход не проходит;
- группу `vaultwarden` и политику «Vaultwarden SSO: group members or superusers», привязанную к приложению.

Членство в группе `vaultwarden` ведётся вручную в интерфейсе authentik (Приложения → Группы). Удаление пользователя из группы блокирует следующий вход, но не отзывает уже выданные токены: срок действия токена — 8 часов (`access_token_validity`).

Вход в vaultwarden выполняется на отдельной странице:

```
https://<домен vaultwarden>/#/sso
```

Перенаправлять корень `https://<домен vaultwarden>/` на `/#/sso` нельзя: обратный адрес после входа в authentik несёт код в сегменте `#code=...`, который сервер не видит, и перенаправление уничтожит этот код.

### Проверка SSO

```
bash scripts/render.sh
python scripts/check-sso.py
```

`check-sso.py` проверяет развёрнутый стек: discovery-конфигурацию authentik, переход vaultwarden в authentik, полный вход и обмен кода на токен. Без `AK_USER`/`AK_PASS` выполняется только проверка до начала входа. С неверным паролем или без членства в группе скрипт завершается с кодом `1` — это отказ политики доступа.

## Headscale и Headplane

Команда `tailscale up --login-server h.<домен>` запускает вход в headscale. Начиная с версии 0.29 headscale самостоятельно запускает OIDC-провайдер при заполненном `oidc.issuer`, поэтому браузер перенаправляется в authentik.

Требования к конфигурации (`services/headscale/headscale/config.yaml.template`):

- `oidc.issuer` — адрес discovery-документа authentik: `https://<домен authentik>/application/o/headscale/`. Это поле включает OIDC: при пустом значении headscale переходит на CLI-аутентификацию без записи в журнале;
- `oidc.client_id` и `oidc.client_secret` — те же значения, что у поставщика `headscale` в authentik (тот же секрет, что в `.env`);
- адрес возврата `https://<домен headscale>/oidc/callback` headscale строит из `server_url`, поэтому он должен совпадать с адресом в blueprint'е;
- `oidc.pkce` — включён, authentik поддерживает S256 (значение видно в его discovery-документе).

Если OIDC не настроен, headscale отображает страницу «Run the command below in the headscale server...». Причина видна в журнале:

```
docker compose logs headscale | grep -i oidc
```

- пусто — в работающем контейнере нет секции `oidc`, контейнер работает с прежним `config.yaml` (см. [docs/deployment.md](deployment.md), раздел «Обновление конфигурации после правки шаблонов»);
- `failed to set up OIDC provider, falling back to CLI based authentication` — authentik недоступен из контейнера: проверьте, что `${authentik__domain}` разрешается в адрес `caddy` на том же узле.

То же сообщение выдаёт проверка конфигурации:

```
docker compose exec headscale headscale configtest
```

Пользователи создаются в headscale при первом входе по OIDC: имя берётся из `preferred_username`, почта — из claim `email`, поэтому сопоставление `email` в blueprint'е отдаёт `email_verified: true`. Отдельный сервис, создававший пользователей headscale заранее, удалён: он заводил пользователей с тем же именем, из-за чего вход по OIDC падал с «username already in use».

Blueprint `headscale-oidc.yaml` создаёт:

- поставщик OIDC `headscale` и приложение с адресом обратного перехода `https://<домен headscale>/oidc/callback` (строгое совпадение адреса);
- отдельное сопоставление области `email` с `email_verified: true` — со встроенным сопоставлением authentik headscale не переносит почту в профиль пользователя;
- группу `access-headscale` (выдаётся автоматизацией управления доступами на базе n8n, см. `services/n8n/catalog.json`) и политику «Headscale SSO: group members or superusers», привязанную к приложению.

Приложение Headplane — консоль администратора headscale; для него действует та же группа доступа, отдельный blueprint `headplane-oidc.yaml`.

## GitLab и ClearML (сервер selfhosted-test)

Сервисы сервера лежат в подмодуле `selfhosted-test/` и запускаются отдельно от основного набора. Caddy и authentik этого репозитория остаются единственной точкой входа: браузер обращается к `gitlab.<домен>` и `cml.<домен>`, caddy проксирует запросы на сервер по адресам из `.env` (`gitlab__upstream` и `clearml__upstream`). Сервер нужен для проверки входа через SSO до переноса настроек на боевые GitLab и ClearML.

Поставщиков создают два blueprint'а:

- `gitlab-oidc.yaml` — провайдер `gitlab`, адрес возврата `https://<gitlab__domain>/users/auth/openid_connect/callback` (строгое совпадение), собственное сопоставление области `email` с `email_verified: true`, группа `access-gitlab`, политика «GitLab SSO: group members or superusers» и приложение GitLab;
- `clearml-oidc.yaml` — провайдер `clearml`, адрес возврата `https://<clearml__domain>/callback`, области `email` (тоже с `email_verified: true`) и `groups` (её читает посредник ClearML), группа `access-clearml`, политика «ClearML SSO: group members or superusers» и приложение ClearML.

### Значения в `.env`

Секрет клиента authentik не выдаёт: значение задаётся заранее и должно совпадать в двух местах — в blueprint провайдера и в конфигурации самого сервиса.

| Родительский `.env` | Дочерний `.env` (`selfhosted-test/`) | Назначение |
|---|---|---|
| `gitlab__domain`, `gitlab__upstream` | — | домен и адрес сервера для caddy |
| `gitlab__oidc_client_secret` | `GITLAB_OIDC_CLIENT_SECRET` в `gitlab/.env` | секрет клиента GitLab |
| `clearml__domain`, `clearml__upstream` | — | домен и адрес сервера для caddy |
| `clearml__oidc_client_secret` | `AUTHENTIK_CLIENT_SECRET` в `clearml/.env` | секрет клиента ClearML |

Адрес authentik и идентификаторы клиентов (`gitlab`, `clearml`) в дочерних `.env` задаются как `AUTHENTIK_URL` и `AUTHENTIK_CLIENT_ID` / `GITLAB_OIDC_CLIENT_ID`; issuer собирается из них, отдельной переменной нет.

### Порядок включения

```
bash scripts/render.sh
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --force-recreate caddy authentik_worker
```

- `authentik_worker` обязателен: blueprint'ы подключены как bind-mount, работающий контейнер продолжает видеть прежние файлы;
- если воркер не подхватил файл, примените его вручную: `docker compose exec -T authentik_worker ak apply_blueprint /blueprints/custom/gitlab-oidc.yaml` (то же для `clearml-oidc.yaml`);
- признак успеха: в интерфейсе authentik (Applications) присутствуют `GitLab` и `ClearML`, в журнале воркера нет ошибок импорта.

### GitLab

В `selfhosted-test/gitlab/.env` задаются `GITLAB_EXTERNAL_URL=https://gitlab.<домен>`, `AUTHENTIK_URL=https://auth.<домен>`, `GITLAB_OIDC_CLIENT_ID=gitlab`, `GITLAB_OIDC_CLIENT_SECRET` (тот же, что `gitlab__oidc_client_secret`), `GITLAB_TRUSTED_PROXIES`, пароль `root` и порты. Затем `docker compose up -d` в папке сервиса: на странице входа появляется кнопка «Authentik». Учётные записи создаются при первом входе, административных прав не получают; вход `root` остаётся аварийным.

### ClearML

В `selfhosted-test/clearml/.env` задаются `CLEARML_UI=https://cml.<домен>`, `AUTHENTIK_URL`, `AUTHENTIK_CLIENT_ID=clearml`, `AUTHENTIK_CLIENT_SECRET` (тот же, что `clearml__oidc_client_secret`), `AUTHENTIK_REDIRECT_URI=https://cml.<домен>/callback`, `AUTHENTIK_GROUP=access-clearml`, `CLEARML_COMPANY`, `SESSION_SECRET` и служебная учётная запись. Ключ и секрет служебной учётной записи выдаёт ClearML: они лежат в контейнере `clearml-apiserver`, файл в `/opt/clearml/config/`, раздел `credentials` → `webserver` (`access_key`, `secret_key`). Затем `docker compose up -d --build` в папке сервиса: вход идёт через посредника, учётная запись ClearML создаётся при первом входе, отключение доступа — удалением из группы `access-clearml`.

### Проверка

- GitLab: вход кнопкой Authentik, имя берётся из `preferred_username`, учётная запись создаётся автоматически; пользователь без `access-gitlab` получает отказ, администраторы authentik проходят без отдельного членства; `root` входит паролем.
- ClearML: участник `access-clearml` входит и получает сессию, посторонний пользователь получает отказ, при первом входе создаётся учётная запись ClearML, выход очищает сессию.
- Общее: адрес возврата в браузере совпадает с указанным в blueprint, caddy отдаёт `X-Forwarded-Proto: https`, в журнале `authentik_worker` нет ошибок импорта.

### Перенос на боевые сервисы

Правки в шаблонах не требуются: укажите в `.env` домены и адреса боевых GitLab и ClearML, выполните `bash scripts/render.sh`, пересоздайте `caddy` и `authentik_worker`, а в конфигурации самих сервисов укажите тот же `client_id`, `client_secret` и issuer. Дочерний репозиторий при этом удаляется: вся настройка входа остаётся в blueprint'ах этого репозитория.

## Synology DSM

Вход в DSM, LDAP-каталог и загрузка файлов — в [docs/nas.md](nas.md).
