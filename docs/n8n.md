# n8n: автоматизация управления доступами

Автоматизация управления доступами на базе n8n: согласование заявок на роли и ресурсы. Пользователь запрашивает роль или ресурс, заявка направляется согласующим в Pachca, по решению доступы выдаются автоматически. Реализация — workflows в `services/n8n/` и вебхуки этого стека.

## Публикация

Интерфейс и вебхуки публикуются через SSO-шлюз `approve__domain`: `caddy` → `authentik_proxy` (outpost `lab-approve-outpost`) → `n8n:5678`. authentik подставляет заголовки `X-Authentik-Email`, `X-Authentik-Uid`, `X-Authentik-Username`, `X-Authentik-Groups`; n8n проверяет их через `AUTHENTIK_API_URL`.

## Вебхуки

- `GET https://${approve__domain}/webhook/onboarding` — W1-Onboarding. При наличии роли аккаунт и автоматические ресурсы выдаются повторяемо (идемпотентно); при отсутствии роли создаётся одна заявка `pending_role` (повторные обращения не создают дубликатов) и сообщение получателям в Pachca с кнопками действий;
- `GET https://${approve__domain}/webhook/decision?id=<uuid>&action=approve_role&role=<role>` (или `action=deny_role`) — W3-Decision: одобрение или отклонение роли и заявок на ресурсы; по решению все отправленные сообщения редактируются на «✅/❌ Заявка … (ФИО)»;
- `GET/POST https://${approve__domain}/webhook/form` — W2-Access: форма запроса ресурсов (повторная заявка на уже выданный или ожидающий ресурс отклоняется);
- `GET/POST https://${approve__domain}/webhook/settings` — W5-Settings: управление получателями уведомлений (только `role-admin`).

## Настройка n8n

Workflow-файлы лежат в `services/n8n/workflows/*.json` (W1-Onboarding, W2-Access, W3-Decision, W4-Provision, W5-Settings). n8n импортирует их при старте из каталога `N8N_IMPORT_WORKFLOWS_FROM_STATIC_FOLDER=/data/workflows` (идентификаторы детерминированы, повторный запуск обновляет существующие workflow).

После правок `services/n8n/scripts/gen_workflows.py` перегенерируйте файлы и перезапускайте контейнер:

```
python services/n8n/scripts/gen_workflows.py
docker compose restart n8n
```

Каталог ресурсов — `services/n8n/catalog.json` (монтируется в `/data/catalog.json`).

Одноразово в интерфейсе n8n создайте credential «Postgres account»: `host=postgres`, `login=n8n`, `db=n8n`, `password` = значение `postgres__postgres_password` из `.env`. Без него ноды БД workflow не выполняются. Остальные переменные n8n (`pachca__*`, `authentik__api_token`, `vaultwarden__api_client_*`, `vaultwarden__admin_*`) подставляются из `.env` автоматически. Значения переменных приведены в [docs/deployment.md](deployment.md), раздел «Одноразовые секреты автоматизации управления доступами».

## Добавление бота Pachca

### Создание бота

1. Войти в Pachca (веб).
2. Автоматизации → Интеграции → Чат-боты и Вебхуки → «+» → тип «Для одного чата».
3. Скопировать токен бота и записать его в `.env`: `pachca__api_token=<токен_бота>`.

### Доступ бота к целевому чату

1. Открыть нужный чат → «Добавление участников» → вкладка «Интеграции» → добавить бота. Без добавления бот не имеет доступа к закрытым каналам и беседам.
2. Открытые каналы бот определяет самостоятельно.

### Получатели уведомлений

Получатели (чаты и личные сообщения) хранятся в БД и управляются через интерфейс: `GET https://${approve__domain}/webhook/settings`, доступ только для `role-admin`. На странице — выпадающие списки чатов и пользователей (получаются через Pachca API), кнопки добавления, отключения и удаления. При пустом списке уведомления не отправляются: заявки создаются, сообщения согласующим не направляются.
