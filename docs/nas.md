# Synology NAS

Три задачи на Synology DSM: вход через SSO, каталог пользователей из authentik, приём загрузок по SFTP. Используемые переменные `.env`: `nas__domain`, `nas__oidc_client_secret`, `nas__ldap_bind_password`, `nas__sftp_upstream`.

## Вход через SSO и каталог из authentik

DSM подключён к authentik двумя blueprint'ами (оба собираются `scripts/render.sh`):

- `nas-oidc.yaml` — поставщик `nas` и приложение NAS: вход кнопкой SSO, MFA и политики authentik;
- `nas-ldap.yaml` — LDAP-поставщик `nas-ldap`, outpost `lab-ldap-outpost` и сервисный аккаунт `cn=ldapservice`: DSM читает пользователей и группы из каталога authentik, создавать их вручную не требуется.

Значения для SSO Client (Панель управления → Domain/LDAP → SSO Client → OpenID Connect):

- Well-known URL: `https://<домен authentik>/application/o/nas/.well-known/openid-configuration`
- Application ID: `nas`; Application Key: `nas__oidc_client_secret` из `.env`
- Redirect URI: `https://<nas__domain>` (ровно так, без `#/signin`)
- Authorization scope: `openid profile email`; Username claim: `preferred_username`

### LDAP-каталог

1. Токен `lab-ldap-outpost` (см. [docs/deployment.md](deployment.md), раздел «Получение outpost token») → `authentik__ldap_outpost_token` в `.env` → `docker compose up -d authentik_ldap`.
2. `nas__ldap_bind_password` в `.env` — пароль сервисного аккаунта; blueprint устанавливает его при импорте, значение понадобится для поля Root DN в DSM.
3. DSM: Панель управления → Domain/LDAP → LDAP: адрес сервера в лабе, порт 389, Base DN `DC=ldap,DC=goauthentik,DC=io`, Root DN `cn=ldapservice,ou=users,DC=ldap,DC=goauthentik,DC=io`, пароль из `.env`. «Проверить подключение» выводит пользователей и группы.
4. Права на общие ресурсы: Панель управления → Группа → Создать → тип «Домен/LDAP» → выбрать группу authentik (например `access-nas`) → назначить права.
5. SSO Client: тип учётной записи «Домен/LDAP» (вход остаётся OIDC, LDAP делает аккаунты существующими).

Ограничения:

- порт 389 публикуется на всех интерфейсах сервера (`docker-compose.yml`); пробрасывать его во внешнюю сеть (через роутер или брандмауэр) запрещено — разрешить только сети лабы или адрес NAS;
- схема authentik не полностью стандартная (`objectClass: group`/`user`): сначала выполните тест подключения в Domain/LDAP; если DSM её не принимает, остаётся автосоздание пользователей скриптом через API authentik;
- локальные аккаунты DSM (admin и подобные) сохраняются и входят паролем; их имена не должны совпадать с именами в каталоге;
- правки каталога применяются в DSM с задержкой (кэш LDAP).

## Загрузка файлов по SFTP (порт 8000/TCP)

Загрузка с внешней сети выполняется по цепочке: внешний `8000/TCP` → сервис `sftp_proxy` (alpine/socat) → `${nas__sftp_upstream}:22` (SFTP DSM). Порт `8000/UDP` закреплён за headscale: TCP и UDP на одном номере — независимые сокеты, дополнительные внешние порты не требуются.

Требуется вне репозитория:

- A-запись `sftp.<базовый домен>` → публичный IP сервера (например `sftp.neuroai-lab.ru`);
- проброс `8000/TCP` тем же устройством, где проброшен `443`, на `VM:8000`;
- переменная `nas__sftp_upstream` в `.env` (на сервере — в GitHub-секрете `ENV_FILE`, см. `.github/workflows/cd.yml`): без неё `sftp_proxy` стартует с пустым адресом и подключения отклоняются.

Учётная запись для загрузки создаётся в DSM:

1. Панель управления → Учётные записи → Создать, например `upload`; группа — только `users`, в администраторы не добавлять.
2. «Общие папки»: выделить только папку под загрузку, права чтения и записи; остальные общие папки не выделять.
3. «Права приложений» и права служб (SMB/FTP/Rsync): запретить все; домашний каталог учётке не выдавать.
4. Файловые службы → FTP → вкладка SFTP → включить (порт 22, трафик поступает только от `sftp_proxy` по локальной сети).
5. Брандмауэр DSM: разрешить `192.168.60.0/24` к порту 22, для WAN запретить; в «Защите учётных записей» включить блокировку после неудачных входов.

Проверка SFTP:

```
docker compose ps sftp_proxy headscale     # sftp_proxy: 0.0.0.0:8000->8000/tcp, headscale: 8000/udp
sftp -P 8000 upload@sftp.<базовый домен>    # ls, put; cd .. за пределы папки должен отказать
```

Работа остальных сервисов не нарушается: `h.<базовый домен>` (headscale), `n.<базовый домен>` (DSM через caddy), остальные HTTPS-сайты.
