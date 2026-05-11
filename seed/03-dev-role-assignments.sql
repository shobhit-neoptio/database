-- ╔════════════════════════════════════════════════════════════════════╗
-- ║  DEVELOPMENT ROLE ASSIGNMENTS — DO NOT USE IN PRODUCTION         ║
-- ╚════════════════════════════════════════════════════════════════════╝
--
-- Wires the demo Platform Admin (created in 02-dev-data.sql) up to the
-- org_admin role (created in 01-rbac-roles.sql) for the Demo Clinic org.
--
-- Order dependency:
--   02-dev-data.sql      creates the org + admin account + provider
--   01-rbac-roles.sql    creates the org_admin / provider / viewer roles
--   THIS FILE (03)       links them via org_member_roles
--
-- Idempotent: ON CONFLICT (id) DO NOTHING.

BEGIN;

\set org_id        '00000000-0000-4000-a000-000000000001'
\set provider_id   '00000000-0000-4000-a000-000000000011'
\set membership_id '00000000-0000-4000-a000-000000000020'
\set admin_role_id '00000000-0000-4000-a000-000000000101'

INSERT INTO shared.org_member_roles (
  id, provider_id, org_id, role_id, assigned_by, status, joined_at, created_at
)
VALUES (
  :'membership_id',
  :'provider_id',
  :'org_id',
  :'admin_role_id',
  :'provider_id',
  'active',
  now(),
  now()
)
ON CONFLICT (id) DO NOTHING;

COMMIT;
