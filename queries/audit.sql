-- ┌──────────────────────────────────────────────────────────────────┐
-- │  Audit Log Queries                                              │
-- │  Paste into psql or a SQL client connected to neoptio_db.       │
-- │                                                                 │
-- │  Architecture:                                                  │
-- │    shared.platform_audit_log  — auth/account events             │
-- │    tenant_{slug}.audit_log    — org-scoped events (per-tenant)  │
-- └──────────────────────────────────────────────────────────────────┘
--
-- Platform audit event types:
--
--   Auth:         account_registered, login_success, login_failure,
--                 email_verified, password_reset_requested, password_changed
--   Account:      account_deactivated, account_reactivated
--   Onboarding:   org_onboarding_invitation_sent,
--                 org_onboarding_invitation_revoked
--
-- Tenant audit event types:
--
--   Org:          org_created, org_suspended, org_reactivated
--   Membership:   member_added, member_removed, membership_approved,
--                 membership_declined, roles_assigned
--   Roles:        role_created, role_updated
--   Invitations:  invitation_sent, invitation_accepted, invitation_revoked,
--                 invitation_resent
--   Onboarding:   org_onboarding_completed
--   Clinical:     patient.created, episode.created, assessment.*, etc.


-- ═══════════════════════════════════════════════════════════════════
-- PLATFORM AUDIT LOG (shared.platform_audit_log)
-- ═══════════════════════════════════════════════════════════════════

-- Recent platform audit events (last 50)
SELECT
  pal.id,
  pal.event_type,
  a.email AS actor,
  pal.ip_address,
  pal.created_at
FROM shared.platform_audit_log pal
LEFT JOIN shared.accounts a ON a.id = pal.account_id
ORDER BY pal.created_at DESC
LIMIT 50;


-- Failed login attempts (last 7 days)
SELECT
  a.email,
  pal.ip_address,
  pal.user_agent,
  pal.detail,
  pal.created_at
FROM shared.platform_audit_log pal
LEFT JOIN shared.accounts a ON a.id = pal.account_id
WHERE pal.event_type = 'login_failure'
  AND pal.created_at >= now() - interval '7 days'
ORDER BY pal.created_at DESC;


-- Accounts with high failed login counts
SELECT
  id,
  email,
  failed_login_count,
  locked_until,
  status
FROM shared.accounts
WHERE failed_login_count > 0
ORDER BY failed_login_count DESC;


-- Security events summary (last 7 days)
SELECT
  event_type,
  count(*) AS total
FROM shared.platform_audit_log
WHERE event_type IN (
  'login_failure', 'login_success',
  'password_reset_requested', 'password_changed',
  'account_deactivated', 'account_reactivated'
)
  AND created_at >= now() - interval '7 days'
GROUP BY event_type
ORDER BY total DESC;


-- Onboarding invitation audit trail
SELECT
  pal.event_type,
  a.email AS actor,
  pal.detail,
  pal.created_at
FROM shared.platform_audit_log pal
LEFT JOIN shared.accounts a ON a.id = pal.account_id
WHERE pal.event_type LIKE 'org_onboarding%'
ORDER BY pal.created_at DESC
LIMIT 50;


-- ═══════════════════════════════════════════════════════════════════
-- TENANT AUDIT LOG (tenant_{slug}.audit_log)
-- ═══════════════════════════════════════════════════════════════════
--
-- Set the target tenant before running these queries:
-- \set target_tenant 'tenant_avengers'

-- Recent tenant audit events (last 50)
-- SET search_path TO :'target_tenant', shared;
SET search_path TO "tenant_avengers", shared;
SELECT
  al.id,
  al.event_type,
  a.email AS actor,
  al.detail,
  al.ip_address,
  al.created_at
FROM audit_log al
LEFT JOIN shared.accounts a ON a.id = al.account_id
ORDER BY al.created_at DESC
LIMIT 50;


-- Event type breakdown for tenant (last 24 hours)
SELECT
  event_type,
  count(*) AS occurrences
FROM audit_log
WHERE created_at >= now() - interval '24 hours'
GROUP BY event_type
ORDER BY occurrences DESC;


-- Invitation audit trail (tenant-scoped)
SELECT
  al.event_type,
  a.email AS actor,
  al.detail,
  al.created_at
FROM audit_log al
LEFT JOIN shared.accounts a ON a.id = al.account_id
WHERE al.event_type IN (
  'invitation_sent', 'invitation_accepted',
  'invitation_revoked', 'invitation_resent'
)
ORDER BY al.created_at DESC
LIMIT 50;


-- Membership changes
SELECT
  al.event_type,
  a.email AS actor,
  al.detail,
  al.created_at
FROM audit_log al
LEFT JOIN shared.accounts a ON a.id = al.account_id
WHERE al.event_type IN (
  'member_added', 'member_removed',
  'membership_approved', 'membership_declined',
  'roles_assigned'
)
ORDER BY al.created_at DESC
LIMIT 50;


-- Reset search path
SET search_path TO shared;
