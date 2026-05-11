-- ┌──────────────────────────────────────────────────────────────────┐
-- │  Tenant Queries                                                 │
-- │  Paste into psql or a SQL client connected to neoptio_db.       │
-- └──────────────────────────────────────────────────────────────────┘

-- List all tenant schemas
SELECT schema_name
FROM information_schema.schemata
WHERE schema_name LIKE 'tenant_%'
ORDER BY schema_name;


-- List all organizations with their schema status
SELECT
  o.id,
  o.name,
  o.slug,
  o.status,
  o.tier,
  o.is_test_org,
  CASE
    WHEN s.schema_name IS NOT NULL THEN 'provisioned'
    ELSE 'missing'
  END AS schema_status,
  o.created_at
FROM shared.organizations o
LEFT JOIN information_schema.schemata s
  ON s.schema_name = 'tenant_' || o.slug
ORDER BY o.created_at;


-- Count tables per tenant schema
SELECT
  t.table_schema,
  count(*) AS table_count
FROM information_schema.tables t
WHERE t.table_schema LIKE 'tenant_%'
  AND t.table_type = 'BASE TABLE'
GROUP BY t.table_schema
ORDER BY t.table_schema;


-- Member count per organization
SELECT
  o.name,
  o.slug,
  count(m.id) AS member_count
FROM shared.organizations o
LEFT JOIN shared.org_member_roles m ON m.org_id = o.id AND m.status = 'active'
GROUP BY o.id, o.name, o.slug
ORDER BY member_count DESC;


-- Roles per organization
SELECT
  o.name  AS org_name,
  r.name  AS role_name,
  r.is_system_role,
  r.permissions,
  (
    SELECT count(*)
    FROM shared.org_member_roles mr
    WHERE mr.role_id = r.id AND mr.status = 'active'
  ) AS member_count
FROM shared.roles r
JOIN shared.organizations o ON o.id = r.org_id
ORDER BY o.name, r.name;


-- Pending onboarding invitations per organization-to-be
SELECT
  oi.email,
  oi.status,
  oi.pre_config->>'tier' AS requested_tier,
  oi.expires_at,
  a.email AS invited_by
FROM shared.org_onboarding_invitations oi
JOIN shared.accounts a ON a.id = oi.invited_by
WHERE oi.status = 'pending'
ORDER BY oi.created_at DESC;


-- Check constraints on shared schema tables
SELECT
  tc.table_name,
  tc.constraint_name,
  cc.check_clause
FROM information_schema.table_constraints tc
JOIN information_schema.check_constraints cc
  ON cc.constraint_name = tc.constraint_name
  AND cc.constraint_schema = tc.constraint_schema
WHERE tc.constraint_schema = 'shared'
  AND tc.constraint_type = 'CHECK'
  AND tc.constraint_name NOT LIKE '%_not_null'
ORDER BY tc.table_name, tc.constraint_name;
