#!/usr/bin/env bash
# Provision a new tenant schema and run Alembic migrations against it.
# Usage: ./database/scripts/provision-tenant.sh <slug>
#
# Steps:
#   1. Validate slug format
#   2. CREATE SCHEMA tenant_<slug>
#   3. Run tenant Alembic migrations (when tenant migration chain exists)

set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <slug>"
  echo "  e.g. $0 acme"
  exit 1
fi

SLUG="$1"
SCHEMA="tenant_${SLUG}"

# Validate slug: lowercase alphanumeric + hyphens, 2-63 chars
if [[ ! "$SLUG" =~ ^[a-z0-9][a-z0-9-]{0,61}[a-z0-9]$ ]]; then
  echo "Error: Invalid slug '${SLUG}'."
  echo "       Must be 2-63 chars, lowercase alphanumeric and hyphens only."
  exit 1
fi

DB_HOST="${PGHOST:-localhost}"
DB_PORT="${PGPORT:-5432}"
DB_NAME="${PGDATABASE:-neoptio_db}"
DB_USER="${PGUSER:-neoptio}"

export PGPASSWORD="${PGPASSWORD:-neoptio}"

PSQL_OPTS="-h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME --set ON_ERROR_STOP=1"

echo "==> Provisioning tenant: $SLUG"
echo "    Schema: $SCHEMA"

# Create the schema
psql $PSQL_OPTS -c "CREATE SCHEMA IF NOT EXISTS \"${SCHEMA}\";"
echo "  -> Schema created."

# Grant permissions to the app role
psql $PSQL_OPTS -c "GRANT USAGE ON SCHEMA \"${SCHEMA}\" TO neoptio_app;"
psql $PSQL_OPTS -c "ALTER DEFAULT PRIVILEGES IN SCHEMA \"${SCHEMA}\" GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO neoptio_app;"
psql $PSQL_OPTS -c "GRANT USAGE ON SCHEMA \"${SCHEMA}\" TO neoptio_readonly;"
psql $PSQL_OPTS -c "ALTER DEFAULT PRIVILEGES IN SCHEMA \"${SCHEMA}\" GRANT SELECT ON TABLES TO neoptio_readonly;"
echo "  -> Permissions granted."

# Run tenant migrations (placeholder until tenant Alembic chain exists)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/../../backend"

if [[ -d "$BACKEND_DIR/alembic_tenant" ]]; then
  echo "  -> Running tenant migrations..."
  cd "$BACKEND_DIR"
  alembic -c alembic_tenant.ini upgrade head
else
  echo "  -> Tenant migration chain not yet created; skipping migrations."
  echo "     Tables (including audit_log) are created by the application's"
  echo "     create_tenant_schema() via TenantBase.metadata.create_all()."
fi

echo "==> Tenant '$SLUG' provisioned successfully."
echo ""
echo "Next: Register the organization in shared.organizations:"
echo "  INSERT INTO shared.organizations (id, name, slug, status, tier, is_test_org, created_at, updated_at)"
echo "  VALUES (gen_random_uuid(), '<Org Name>', '${SLUG}', 'active', 'standard', false, now(), now());"
