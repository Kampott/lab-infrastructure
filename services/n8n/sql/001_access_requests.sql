CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS access_requests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  requested_at timestamptz NOT NULL DEFAULT now(),
  requester_email text NOT NULL,
  requester_authentik_id text,
  requester_name text,
  request_type text NOT NULL DEFAULT 'access',
  resource_id text,
  resource_type text,
  resource_name text,
  category text,
  status text NOT NULL DEFAULT 'pending',
  approver_group text,
  decided_by text,
  decided_at timestamptz,
  execution_result jsonb,
  notes text,
  pachca_message_id bigint
);
CREATE INDEX IF NOT EXISTS idx_access_requests_status ON access_requests(status);
CREATE INDEX IF NOT EXISTS idx_access_requests_email ON access_requests(requester_email);

CREATE TABLE IF NOT EXISTS access_audit (
  id bigserial PRIMARY KEY,
  ts timestamptz NOT NULL DEFAULT now(),
  request_id uuid REFERENCES access_requests(id) ON DELETE CASCADE,
  actor text,
  action text,
  target text,
  detail jsonb
);

