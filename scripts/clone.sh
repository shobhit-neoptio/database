#!/usr/bin/env bash
# Stand up a complete copy of the Neoptio database from scratch.
#
# Usage:
#   ./database/scripts/clone.sh                    # fresh DB with migrations + seed
#   ./database/scripts/clone.sh --from <dump_file> # fresh DB restored from a backup
#
# What this does (in order):
#   1. Creates the target database (if it doesn't exist)
#   2. Runs config scripts (extensions, shared schema, app roles)
#   3. Either:
#      a) Restores from a backup (--from), or
#      b) Runs Alembic migrations + seed data
#   4. Prints a summary of what was created
#
# Target connection is controlled by the same env vars as other scripts.
# To clone to a differently-named database, set PGDATABASE before running.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DATABASE_DIR="$SCRIPT_DIR/.."
BACKEND_DIR="$DATABASE_DIR/../backend"
CONFIG_DIR="$DATABASE_DIR/config"

DB_HOST="${PGHOST:-localhost}"
DB_PORT="${PGPORT:-5432}"
DB_NAME="${PGDATABASE:-neoptio_db}"
DB_USER="${PGUSER:-neoptio}"

export PGPASSWORD="${PGPASSWORD:-neoptio}"

PSQL_OPTS="-h $DB_HOST -p $DB_PORT -U $DB_USER"
FROM_BACKUP=""

# Parse args
while [[ $# -gt 0 ]]; do
  case "$1" in
    --from)
      FROM_BACKUP="$2"
      if [[ ! -f "$FROM_BACKUP" ]]; then
        echo "Error: Backup file not found: $FROM_BACKUP"
        exit 1
      fi
      shift 2
      ;;
    *)
      echo "Usage: $0 [--from <backup_file>]"
      exit 1
      ;;
  esac
done

echo "╔══════════════════════════════════════════╗"
echo "║     Neoptio Database Clone               ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "  Target: ${DB_HOST}:${DB_PORT}/${DB_NAME}"
if [[ -n "$FROM_BACKUP" ]]; then
  echo "  Source: $FROM_BACKUP"
else
  echo "  Source: fresh (migrations + seed)"
fi
echo ""
read -rp "Continue? [y/N] " confirm
if [[ "$confirm" != [yY] ]]; then
  echo "Aborted."
  exit 0
fi

# ── Step 1: Create database if it doesn't exist ──
echo ""
echo "==> Step 1: Ensuring database exists..."
DB_EXISTS=$(psql $PSQL_OPTS -d postgres -tAc \
  "SELECT 1 FROM pg_database WHERE datname = '${DB_NAME}';" 2>/dev/null || true)

if [[ "$DB_EXISTS" != "1" ]]; then
  psql $PSQL_OPTS -d postgres -c "CREATE DATABASE \"${DB_NAME}\";"
  echo "  -> Created database: $DB_NAME"
else
  echo "  -> Database already exists: $DB_NAME"
fi

# ── Step 2: Run config scripts (extensions, schema, roles) ──
echo ""
echo "==> Step 2: Running config scripts..."
for f in "$CONFIG_DIR"/0*.sql; do
  fname=$(basename "$f")
  echo "  -> $fname"
  psql $PSQL_OPTS -d "$DB_NAME" --set ON_ERROR_STOP=1 -q -f "$f"
done
echo "  -> Config complete."

# ── Step 3a: Restore from backup ──
if [[ -n "$FROM_BACKUP" ]]; then
  echo ""
  echo "==> Step 3: Restoring from backup..."

  # Restore roles if available
  ROLES_FILE="${FROM_BACKUP%.dump}.roles.sql"
  if [[ -f "$ROLES_FILE" ]]; then
    echo "  -> Restoring cluster roles..."
    psql $PSQL_OPTS -d postgres -f "$ROLES_FILE" --set ON_ERROR_STOP=0 -q 2>/dev/null || true
  fi

  echo "  -> Restoring data..."
  pg_restore \
    -h "$DB_HOST" \
    -p "$DB_PORT" \
    -U "$DB_USER" \
    -d "$DB_NAME" \
    --clean \
    --if-exists \
    --verbose \
    "$FROM_BACKUP" 2>&1 | tail -5

# ── Step 3b: Fresh setup with migrations + seed ──
else
  echo ""
  echo "==> Step 3: Running Alembic migrations..."
  cd "$BACKEND_DIR"
  alembic upgrade head
  echo "  -> Migrations complete."

  echo ""
  echo "==> Step 4: Seeding data..."
  "$SCRIPT_DIR/seed.sh"
fi

# ── Summary ──
echo ""
echo "==> Clone complete. Summary:"
echo ""
psql $PSQL_OPTS -d "$DB_NAME" -c "
  SELECT
    schemaname,
    count(*) AS tables,
    pg_size_pretty(sum(pg_total_relation_size(schemaname || '.' || relname))) AS total_size
  FROM pg_stat_user_tables
  GROUP BY schemaname
  ORDER BY schemaname;
"
echo ""
echo "Database roles:"
psql $PSQL_OPTS -d "$DB_NAME" -tAc "
  SELECT rolname FROM pg_roles
  WHERE rolname LIKE 'neoptio%'
  ORDER BY rolname;
"
echo ""
echo "==> Ready. Connect with:"
echo "    psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME"
