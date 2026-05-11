#!/usr/bin/env bash
# Restore a database from a pg_dump custom-format backup.
# Usage: ./database/scripts/restore.sh <backup_file>
#
# If a matching .roles.sql file exists next to the dump, roles are
# restored first so that object ownership is preserved.
#
# Example:
#   ./restore.sh database/backups/neoptio_db_20260411_120000.dump
#
# This will also look for:
#   database/backups/neoptio_db_20260411_120000.roles.sql
#
# WARNING: This drops and recreates all objects in the backup.

set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup_file>"
  echo "  e.g. $0 database/backups/neoptio_db_20260411_120000.dump"
  exit 1
fi

BACKUP_FILE="$1"

if [[ ! -f "$BACKUP_FILE" ]]; then
  echo "Error: File not found: $BACKUP_FILE"
  exit 1
fi

DB_HOST="${PGHOST:-localhost}"
DB_PORT="${PGPORT:-5432}"
DB_NAME="${PGDATABASE:-neoptio_db}"
DB_USER="${PGUSER:-neoptio}"

export PGPASSWORD="${PGPASSWORD:-neoptio}"

# Derive the roles file path from the dump file name
ROLES_FILE="${BACKUP_FILE%.dump}.roles.sql"

echo "==> Restoring ${DB_NAME} on ${DB_HOST}:${DB_PORT}"
echo "    Data:  $BACKUP_FILE"
if [[ -f "$ROLES_FILE" ]]; then
  echo "    Roles: $ROLES_FILE"
else
  echo "    Roles: (not found — skipping role restore)"
fi
echo ""
read -rp "This will overwrite existing data. Continue? [y/N] " confirm
if [[ "$confirm" != [yY] ]]; then
  echo "Aborted."
  exit 0
fi

# 1. Restore roles first (if the file exists)
if [[ -f "$ROLES_FILE" ]]; then
  echo "  -> Restoring cluster roles..."
  psql \
    -h "$DB_HOST" \
    -p "$DB_PORT" \
    -U "$DB_USER" \
    -d postgres \
    -f "$ROLES_FILE" \
    --set ON_ERROR_STOP=0 \
    -q 2>/dev/null || true
  echo "  -> Roles restored."
fi

# 2. Restore database data
echo "  -> Restoring database..."
pg_restore \
  -h "$DB_HOST" \
  -p "$DB_PORT" \
  -U "$DB_USER" \
  -d "$DB_NAME" \
  --clean \
  --if-exists \
  --verbose \
  "$BACKUP_FILE"

echo "==> Restore complete."
