#!/usr/bin/env bash
# Apply seed data to a running database.
# Usage: ./database/scripts/seed.sh
#
# Order: org + account (02) → roles (01) → role assignments (03)
# Idempotent — safe to re-run.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SEED_DIR="$SCRIPT_DIR/../seed"

DB_HOST="${PGHOST:-localhost}"
DB_PORT="${PGPORT:-5432}"
DB_NAME="${PGDATABASE:-neoptio_db}"
DB_USER="${PGUSER:-neoptio}"

export PGPASSWORD="${PGPASSWORD:-neoptio}"

PSQL_OPTS="-h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME --set ON_ERROR_STOP=1"

echo "==> Seeding database ${DB_NAME} on ${DB_HOST}:${DB_PORT}"

# Order matters: 02 (org) → 01 (roles, FK org_id) → 03 (memberships, FK role_id)
echo "  -> 02-dev-data.sql (org, account, provider)..."
psql $PSQL_OPTS -f "$SEED_DIR/02-dev-data.sql"

echo "  -> 01-rbac-roles.sql (system roles)..."
psql $PSQL_OPTS -f "$SEED_DIR/01-rbac-roles.sql"

if [ -f "$SEED_DIR/03-dev-role-assignments.sql" ]; then
  echo "  -> 03-dev-role-assignments.sql (role assignments)..."
  psql $PSQL_OPTS -f "$SEED_DIR/03-dev-role-assignments.sql"
else
  echo "  -> 03-dev-role-assignments.sql not found — skipping (assignments are seeded by avengers_seed.py / justice_league_seed.py)."
fi

echo "  -> avengers_seed.py (Avengers theme — shared + tenant data)..."
BACKEND_DIR="$SCRIPT_DIR/../../backend"
if command -v python3 &> /dev/null; then
  PY_BIN=python3
elif command -v python &> /dev/null; then
  PY_BIN=python
else
  PY_BIN=""
fi

if [ -n "$PY_BIN" ]; then
  PYTHONPATH="$BACKEND_DIR/src" "$PY_BIN" "$SEED_DIR/avengers_seed.py"
  # Justice League seed depends on the canonical clinical_report template
  # row created by the Avengers seed — keep this strict ordering.
  echo "  -> justice_league_seed.py (Justice League theme — shared + tenant data)..."
  PYTHONPATH="$BACKEND_DIR/src" "$PY_BIN" "$SEED_DIR/justice_league_seed.py"
else
  echo "  !! Python not found — skipping avengers_seed.py and justice_league_seed.py"
fi

echo "==> Seeding complete."
