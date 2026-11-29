# vaultwarden

Конфигурация сервиса — в корневом `docker-compose.yml`, конфигурация authentik — в `services/authentik/blueprints/vaultwarden-oidc.yaml`.

## Что не так

При первом входе через SSO vaultwarden сам заводит учётную запись, но без мастер-пароля и ключей. Такая запись не открывается: веб-интерфейс считает введённый идентификатор идентификатором организации и обращается к `/api/organizations/...`, которых в vaultwarden нет, — ответ `401 Error getting the organization id`. Проверено на 1.37.1 и 1.37.3, обновление не помогает.

Следствие: учётную запись создают до первого входа через SSO, чтобы человек сам задал мастер-пароль. Вход на `/#/sso` свяжет её с authentik по адресу почты. Панель `/admin` отключена, пока не задан `ADMIN_TOKEN`, а приглашение через неё отказывает, если пользователь уже есть, — приглашать тоже нужно до первого входа.

Мастер-пароль — ключ шифрования: сервер его не видит, authentik решает только вопрос допуска.

## Порядок для нового пользователя

1. `docker compose stop vaultwarden`.
2. Создайте временный `docker-compose.override.sso-signup.yml` и поднимите vaultwarden с ним, добавив `-f docker-compose.override.sso-signup.yml` к обычной команде запуска:

   ```yaml
   services:
     vaultwarden:
       environment:
         SSO_ONLY: "false"
   ```

3. Пользователь регистрируется на `https://<домен vaultwarden>/#/register` и задаёт мастер-пароль.
4. Удалите `docker-compose.override.sso-signup.yml` и снова поднимите vaultwarden без него.
5. Вход на `https://<домен vaultwarden>/#/sso`.

Шаги 2 и 4 выполняются с теми же файлами `-f`, которыми обычно запускается стек: `docker-compose.local.yml` с локальным сертификатом трогать нельзя.
