-- ┌──────────────────────────────────────────────────────────────────┐
-- │  Invitation & Onboarding Queries                               │
-- │  Paste into psql or a SQL client connected to neoptio_db.      │
-- └──────────────────────────────────────────────────────────────────┘

-- ── Org-to-org invitations (invite a provider to an existing org) ──

-- All pending invitations
SELECT
  i.id,
  i.email,
  o.name   AS org_name,
  r.name   AS role,
  a.email  AS invited_by,
  i.expires_at,
  i.created_at
FROM shared.invitations i
JOIN shared.organizations o ON o.id = i.org_id
JOIN shared.roles r         ON r.id = i.role_id
JOIN shared.providers p     ON p.id = i.invited_by
JOIN shared.accounts a      ON a.id = p.account_id
WHERE i.status = 'pending'
ORDER BY i.created_at DESC;


-- Invitation status breakdown per org
SELECT
  o.name AS org_name,
  i.status,
  count(*) AS total
FROM shared.invitations i
JOIN shared.organizations o ON o.id = i.org_id
GROUP BY o.name, i.status
ORDER BY o.name, i.status;


-- Expired invitations that were never accepted
SELECT
  i.id,
  i.email,
  o.name AS org_name,
  i.expires_at,
  i.created_at
FROM shared.invitations i
JOIN shared.organizations o ON o.id = i.org_id
WHERE i.status = 'pending'
  AND i.expires_at < now()
ORDER BY i.expires_at;


-- ── Org onboarding invitations (create a new org) ──

-- All onboarding invitations with status
SELECT
  oi.id,
  oi.email,
  oi.status,
  a.email  AS invited_by,
  oi.pre_config,
  o.name   AS resulting_org,
  oi.expires_at,
  oi.accepted_at,
  oi.created_at
FROM shared.org_onboarding_invitations oi
JOIN shared.accounts a ON a.id = oi.invited_by
LEFT JOIN shared.organizations o ON o.id = oi.org_id
ORDER BY oi.created_at DESC;


-- Pending onboarding invitations (waiting to be completed)
SELECT
  oi.id,
  oi.email,
  a.email        AS invited_by,
  oi.pre_config,
  oi.expires_at,
  oi.expires_at - now() AS time_remaining,
  oi.created_at
FROM shared.org_onboarding_invitations oi
JOIN shared.accounts a ON a.id = oi.invited_by
WHERE oi.status = 'pending'
  AND oi.expires_at > now()
ORDER BY oi.expires_at ASC;


-- Onboarding status breakdown
SELECT
  status,
  count(*) AS total
FROM shared.org_onboarding_invitations
GROUP BY status
ORDER BY total DESC;


-- Completed onboarding: who created which org
SELECT
  oi.email,
  o.name  AS org_name,
  o.slug,
  o.tier,
  oi.accepted_at,
  oi.created_at  AS invited_at,
  oi.accepted_at - oi.created_at AS time_to_complete
FROM shared.org_onboarding_invitations oi
JOIN shared.organizations o ON o.id = oi.org_id
WHERE oi.status = 'accepted'
ORDER BY oi.accepted_at DESC;
