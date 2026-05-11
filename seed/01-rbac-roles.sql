-- Default RBAC role definitions.
--
-- Roles are org-scoped in the shared.roles table. This seed creates
-- the three system roles for the "demo" development organization.
-- These must match DEFAULT_ROLES in services.py and use permission
-- values from the Permission enum in enums.py.
--
-- The companion dev-data script (02-dev-data.sql) creates the org
-- itself and must run first — or run both via seed.sh which handles
-- ordering.
--
-- Idempotent: uses ON CONFLICT to skip existing rows.

BEGIN;

-- Fixed UUIDs for deterministic dev setup
-- Org UUID must match 02-dev-data.sql
\set demo_org_id  '00000000-0000-4000-a000-000000000001'

INSERT INTO shared.roles (id, org_id, name, description, permissions, is_system_role, created_at, updated_at)
VALUES
  (
    '00000000-0000-4000-a000-000000000101',
    :'demo_org_id',
    'org_admin',
    'Full administrative access to the organization',
    '["view_patients", "edit_patients", "create_patients", "delete_patients", "manage_providers", "manage_roles", "manage_org", "view_audit_log", "manage_templates", "manage_assessments", "manage_care_teams", "manage_access_policies", "view_break_glass_log", "revoke_break_glass", "upload_documents", "manage_care_plans", "manage_episodes", "manage_tasks", "manage_clinical_models", "assign_assessments", "administer_assessments", "view_screening_results"]'::jsonb,
    true,
    now(), now()
  ),
  (
    '00000000-0000-4000-a000-000000000102',
    :'demo_org_id',
    'provider',
    'Clinical provider with patient access',
    '["view_patients", "edit_patients", "create_patients", "manage_assessments", "manage_care_plans", "manage_episodes", "manage_tasks", "manage_care_teams", "upload_documents", "manage_clinical_models", "assign_assessments", "administer_assessments", "view_screening_results"]'::jsonb,
    true,
    now(), now()
  ),
  (
    '00000000-0000-4000-a000-000000000103',
    :'demo_org_id',
    'viewer',
    'Read-only access',
    '["view_patients"]'::jsonb,
    true,
    now(), now()
  )
ON CONFLICT DO NOTHING;

COMMIT;
