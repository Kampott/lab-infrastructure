-- 004: ФИО заявителя, получатели/сообщения уведомлений, жёсткая защита от дублей
ALTER TABLE access_requests ADD COLUMN IF NOT EXISTS requester_display_name text;

-- view зависит от notes -> снять перед DROP COLUMN
DROP VIEW IF EXISTS v_pending_approvals;

CREATE TABLE IF NOT EXISTS notify_targets (
  id          bigserial PRIMARY KEY,
  entity_type text NOT NULL CHECK (entity_type IN ('discussion','user')),
  entity_id   bigint NOT NULL,
  title       text,
  active      boolean NOT NULL DEFAULT true,
  created_at  timestamptz NOT NULL DEFAULT now(),
  created_by  text,
  UNIQUE (entity_type, entity_id)
);

CREATE TABLE IF NOT EXISTS notify_messages (
  id          bigserial PRIMARY KEY,
  request_id  uuid NOT NULL REFERENCES access_requests(id) ON DELETE CASCADE,
  target_id   bigint REFERENCES notify_targets(id) ON DELETE SET NULL,
  entity_type text NOT NULL DEFAULT 'discussion',
  entity_id   bigint NOT NULL DEFAULT 0,
  message_id  bigint NOT NULL,
  resolved    boolean NOT NULL DEFAULT false,
  created_at  timestamptz NOT NULL DEFAULT now(),
  resolved_at timestamptz,
  UNIQUE (request_id, entity_type, entity_id)
);
CREATE INDEX IF NOT EXISTS idx_notify_messages_request ON notify_messages(request_id);

-- переносим legacy pachca_message_id (entity неизвестна -> заглушка discussion/0)
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM information_schema.columns
             WHERE table_name='access_requests' AND column_name='pachca_message_id') THEN
    INSERT INTO notify_messages (request_id, entity_type, entity_id, message_id, resolved)
    SELECT id, 'discussion', 0, pachca_message_id,
           CASE WHEN status IN ('approved','denied','role_granted','role_denied')
                THEN true ELSE false END
    FROM access_requests
    WHERE pachca_message_id IS NOT NULL
    ON CONFLICT (request_id, entity_type, entity_id) DO NOTHING;
  END IF;
END $$;

ALTER TABLE access_requests DROP COLUMN IF EXISTS pachca_message_id;
ALTER TABLE access_requests DROP COLUMN IF EXISTS execution_result;
ALTER TABLE access_requests DROP COLUMN IF EXISTS notes;

-- снять возможные дубли, накопленные до фикса (оставляем самую раннюю заявку)
WITH ranked AS (
  SELECT id, row_number() OVER (
           PARTITION BY requester_authentik_id, resource_id
           ORDER BY requested_at, id) AS rn
  FROM access_requests
  WHERE status IN ('pending','pending_approval','pending_role')
)
UPDATE access_requests a
   SET status = 'denied', decided_by = 'system-dedup', decided_at = now()
  FROM ranked r
 WHERE a.id = r.id AND r.rn > 1;


 -- дедуп оставшихся auto-дублей (двойные клики по auto-ресурсам)
DELETE FROM access_requests a
 USING access_requests b
 WHERE a.status = 'auto' AND b.status = 'auto'
   AND a.requester_authentik_id = b.requester_authentik_id
   AND a.resource_id = b.resource_id
   AND a.id > b.id;

-- отдельный арбитр для auto (см. W2_INSERT_AUTO_SQL)
CREATE UNIQUE INDEX IF NOT EXISTS uq_access_auto
  ON access_requests (requester_authentik_id, resource_id)
  WHERE status = 'auto';

-- жёсткий инвариант: одна незакрытая заявка на (пользователь, ресурс)
CREATE UNIQUE INDEX IF NOT EXISTS uq_access_pending
  ON access_requests (requester_authentik_id, resource_id)
  WHERE status IN ('pending','pending_approval','pending_role');

CREATE INDEX IF NOT EXISTS idx_access_dedup
  ON access_requests (requester_authentik_id, resource_id, status);

CREATE VIEW v_pending_approvals AS
SELECT id, requested_at, requester_email, requester_name, requester_display_name,
       request_type, resource_id, resource_name, category, status, approver_group
FROM access_requests
WHERE status IN ('pending','pending_approval','pending_role');