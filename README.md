# Database Operations

Database engineering and operations toolkit for the Neoptio platform. This folder contains everything needed to bootstrap, manage, and operate the PostgreSQL database outside of application code.

## Shared Schema — 11 Tables

The identity module manages these tables in the `shared` schema (created by Alembic migrations in `backend/`):

| Table | Purpose |
|-------|---------|
| `accounts` | User accounts (email, password hash, MFA, status) |
| `providers` | Provider profiles linked to accounts |
| `organizations` | Multi-tenant organizations (name, slug, tier) |
| `org_member_roles` | Provider ↔ organization associations with single role |
| `roles` | Org-scoped RBAC roles with JSON permission arrays |
| `identifier_types` | Org-specific provider identifier definitions (NPI, DEA, etc.) |
| `provider_identifiers` | Actual identifier values per membership |
| `invitations` | Invite a provider to join an existing org |
| `org_onboarding_invitations` | Invite someone to create a new org |
| `platform_audit_log` | Auth/account audit trail (login, registration, password events) |

## Tenant Schema — `tenant_{slug}`

Each organization gets its own schema containing clinical data and an org-scoped audit log:

| Table | Purpose |
|-------|---------|
| `audit_log` | Org-scoped immutable audit trail (21 CFR Part 11, IEC 62304) |
| `patients` | Patient demographics |
| `patient_identifiers` | Patient identifier values (MRN, etc.) |
| `care_plans` | Central patient-condition document (medical history, treatment goals) |
| `episodes` | Treatment phases within a care plan |
| `tasks` | Activities within an episode (assessments, sessions, homework) |
| `care_teams` | Care team definitions (scoped to care plans) |
| `care_team_members` | Team member assignments with role and responsibility |
| `documents` | Clinical documents (scoped to care plans) |
| `care_plan_access_policies` | Break-glass access policy (org default + per-plan overrides) |
| `break_glass_grants` | Emergency access grants |
| `break_glass_access_log` | Session-level tracking during break-glass access |

**Audit log split rationale:** Org-scoped events (membership, roles, invitations, clinical activity) are stored in `tenant_{slug}.audit_log` for structural data isolation required by CDS/SaMD regulatory standards. Auth/account events that have no org context (login, registration, password changes) remain in `shared.platform_audit_log`.

All status and enum columns have database-level `CHECK` constraints ensuring only valid values can be stored.

## Folder Structure

```
database/
├── config/                     Docker init scripts (auto-mounted)
│   ├── 01-extensions.sql       uuid-ossp, pgcrypto
│   ├── 02-schemas.sql          CREATE SCHEMA shared
│   └── 03-app-roles.sql        Least-privilege DB roles
│
├── seed/                       Seed data
│   ├── 01-rbac-roles.sql       System roles: org_admin, provider, viewer
│   └── 02-dev-data.sql         Dev bootstrap: org, admin account, membership
│
├── queries/                    Reusable SQL snippets
│   ├── tenants.sql             Org listing, schema status, roles, check constraints
│   ├── invitations.sql         Invitation + onboarding invitation queries
│   ├── audit.sql               Audit log queries, security events, onboarding trail
│   └── diagnostics.sql         Table sizes, index usage, connections, bloat
│
├── scripts/                    Operations shell scripts
│   ├── menu.sh                 Interactive operations menu
│   ├── seed.sh                 Apply seed data
│   ├── backup.sh               pg_dump + pg_dumpall (data + roles)
│   ├── restore.sh              pg_restore with auto role detection
│   ├── clone.sh                Full DB copy (fresh or from backup)
│   └── provision-tenant.sh     Create tenant schema + permissions
│
├── backups/                    Backup output (gitignored)
└── legacy-approch.md           Legacy system reference
```

## Quick Start

### 1. Start the database

```bash
docker compose up -d postgres
```

The `config/` scripts run automatically on first init, creating extensions, the `shared` schema, and application database roles.

### 2. Run Alembic migrations

```bash
cd backend
alembic upgrade head
```

This creates all 11 tables in the `shared` schema with foreign keys, indexes, and CHECK constraints.

### 3. Seed development data

```bash
./database/scripts/seed.sh
```

This creates a **Demo Clinic** organization and a platform admin account:

| Field    | Value              |
|----------|--------------------|
| Email    | admin@neoptio.dev  |
| Password | Neoptio@2026!      |

It also seeds three system roles (`org_admin`, `provider`, `viewer`) with permissions matching the Python `Permission` enum.

### 4. Use the operations menu

```bash
./database/scripts/menu.sh
```

Provides an interactive menu for migrations, seeding, backup/restore, tenant provisioning, and diagnostics.

## Connection Defaults

All scripts read connection details from environment variables with these defaults:

| Variable     | Default      |
|--------------|--------------|
| `PGHOST`     | localhost    |
| `PGPORT`     | 5432         |
| `PGDATABASE` | neoptio_db   |
| `PGUSER`     | neoptio      |
| `PGPASSWORD` | neoptio      |

The backend application uses decomposed config fields (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_DRIVER`) in `.env.dev` instead of a single connection string.

## Database Roles

| Role                 | Purpose                           | Dev Password       |
|----------------------|-----------------------------------|-------------------|
| `neoptio`            | Superuser (Docker default)        | neoptio           |
| `neoptio_app`        | Application read/write            | neoptio_app_dev   |
| `neoptio_readonly`   | Analytics / reporting (read-only) | neoptio_ro_dev    |
| `neoptio_migrations` | DDL for Alembic migrations        | neoptio_mig_dev   |

In production, credentials are managed through your secrets manager and the dev passwords above are never used.

## CHECK Constraints

All enum/status columns are protected by `CHECK` constraints at the database level:

| Table | Constraint | Allowed Values |
|-------|-----------|---------------|
| `accounts` | `ck_accounts_status` | pending, active, suspended, deactivated |
| `organizations` | `ck_organizations_status` | active, suspended, deactivated |
| `organizations` | `ck_organizations_tier` | standard, enterprise |
| `org_member_roles` | `ck_org_member_roles_status` | requested, invited, active, suspended, declined, removed |
| `invitations` | `ck_invitations_status` | pending, accepted, expired, revoked |
| `org_onboarding_invitations` | `ck_org_onboarding_invitations_status` | pending, accepted, expired, revoked |

## Provisioning a New Tenant

```bash
./database/scripts/provision-tenant.sh acme
```

This creates `tenant_acme` schema with appropriate permissions. After provisioning, register the organization in the `shared.organizations` table (the script prints the INSERT statement).

## Backup & Restore

Backups produce **two files** — the data dump and the cluster roles — because `pg_dump` does not include roles (they are cluster-level objects in PostgreSQL).

```bash
# Create a full backup (data + roles)
./database/scripts/backup.sh

# Output:
#   database/backups/neoptio_db_20260411_120000.dump       (schemas + data)
#   database/backups/neoptio_db_20260411_120000.roles.sql  (roles + passwords)
```

```bash
# Restore from a backup (roles are restored automatically if the .roles.sql file exists)
./database/scripts/restore.sh database/backups/neoptio_db_20260411_120000.dump
```

Both files are needed to fully recreate the database on a fresh PostgreSQL instance. The restore script automatically detects and applies the roles file before restoring data.

## Cloning a Database

To stand up a complete copy of the database from scratch:

```bash
# Fresh clone: creates DB, runs config scripts, Alembic migrations, and seed data
./database/scripts/clone.sh

# Clone from a backup: creates DB, runs config scripts, restores roles + data
./database/scripts/clone.sh --from database/backups/neoptio_db_20260411_120000.dump
```

To clone into a differently-named database, set `PGDATABASE` before running:

```bash
PGDATABASE=neoptio_db_copy ./database/scripts/clone.sh
```

## Query Library

The `queries/` folder contains ready-to-use SQL snippets for common operational tasks. Copy-paste into `psql` or any SQL client:

- **tenants.sql** — List schemas, verify provisioning, member counts, roles per org, check constraints
- **invitations.sql** — Pending invitations, onboarding invitations, completion tracking
- **audit.sql** — Recent events, security events, failed logins, onboarding audit trail, invitation trail
- **diagnostics.sql** — Table sizes, unused indexes, long queries, bloat
