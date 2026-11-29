DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_constraint
             WHERE conname='chk_access_status' AND conrelid='access_requests'::regclass) THEN
    ALTER TABLE access_requests DROP CONSTRAINT chk_access_status;
  END IF;
  ALTER TABLE access_requests ADD CONSTRAINT chk_access_status
    CHECK (status IN ('pending','pending_approval','approved','denied','auto',
                      'pending_role','role_granted','role_denied'));
END $$;

DO $$ BEGIN
  ALTER TABLE access_requests ADD CONSTRAINT chk_access_request_type
    CHECK (request_type IN ('access','edu','credential','account','repo-role','resource-instance'));
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE INDEX IF NOT EXISTS idx_access_resources ON access_requests(resource_id);
CREATE INDEX IF NOT EXISTS idx_access_approver_group ON access_requests(approver_group);

CREATE TABLE IF NOT EXISTS catalog_snapshot (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  loaded_at timestamptz NOT NULL DEFAULT now(),
  catalog_version int NOT NULL DEFAULT 2,
  payload jsonb NOT NULL
);

-- v_pending_approvals принадлежит 004 (актуальный состав колонок);
-- здесь — только для совместимости, если 002 применяют без 004.
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM information_schema.columns
             WHERE table_name='access_requests' AND column_name='notes') THEN
    CREATE OR REPLACE VIEW v_pending_approvals AS
    SELECT id, requested_at, requester_email, requester_name, request_type,
           resource_id, resource_name, category, status, approver_group, notes
    FROM access_requests
    WHERE status IN ('pending','pending_approval','pending_role');
  END IF;
END $$;