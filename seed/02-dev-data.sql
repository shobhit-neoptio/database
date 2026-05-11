-- ╔════════════════════════════════════════════════════════════════════╗
-- ║  DEVELOPMENT SEED DATA — DO NOT USE IN PRODUCTION               ║
-- ╚════════════════════════════════════════════════════════════════════╝
--
-- Creates:
--   1. A "Demo Clinic" organization (slug: demo)
--   2. A platform admin account (admin@neoptio.dev / Neoptio@2026!)
--   3. A provider profile for the admin
--   4. An org membership linking admin to Demo Clinic
--
-- Password hash is Argon2id, generated for "Neoptio@2026!"
-- If the hash format changes, regenerate with:
--   python -c "from argon2 import PasswordHasher; print(PasswordHasher().hash('Neoptio@2026!'))"
--
-- Idempotent: uses ON CONFLICT to skip existing rows.

BEGIN;

-- Fixed UUIDs for deterministic dev setup
\set org_id       '00000000-0000-4000-a000-000000000001'
\set account_id   '00000000-0000-4000-a000-000000000010'
\set provider_id  '00000000-0000-4000-a000-000000000011'
\set membership_id '00000000-0000-4000-a000-000000000020'

-- 1. Demo organization
INSERT INTO shared.organizations (id, name, slug, tier, status, is_test_org, settings, created_at, updated_at)
VALUES (
  :'org_id',
  'Demo Clinic',
  'demo',
  'standard',
  'active',
  true,
  '{"timezone": "America/New_York"}'::jsonb,
  now(), now()
)
ON CONFLICT (id) DO NOTHING;

-- 2. Platform admin account
--    Password: Neoptio@2026!
INSERT INTO shared.accounts (id, email, password_hash, auth_provider, status, is_platform_admin, failed_login_count, token_version, created_at, updated_at)
VALUES (
  :'account_id',
  'admin@neoptio.dev',
  '$argon2id$v=19$m=65536,t=3,p=4$xw7AGCfcvDZIWNhxTt3hmw$eeMSA5LqThGpPL3n+h01ZTatGW8nHKg+9+/t3dbh16o',
  'local',
  'active',
  true,
  0,
  0,
  now(), now()
)
ON CONFLICT (id) DO NOTHING;

-- 3. Provider profile
INSERT INTO shared.providers (id, account_id, first_name, last_name, display_name, phone, created_at, updated_at)
VALUES (
  :'provider_id',
  :'account_id',
  'Platform',
  'Admin',
  'Platform Admin',
  '',
  now(), now()
)
ON CONFLICT (id) DO NOTHING;

-- NOTE: The demo admin's org_member_role insert lives in
--       03-dev-role-assignments.sql. It runs AFTER 01-rbac-roles.sql so the
--       admin role row exists in shared.roles before the membership FK fires.

COMMIT;
