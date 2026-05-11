#!/usr/bin/env bash
# Create a full backup of the database: data dump + cluster roles.
# Usage: ./database/scripts/backup.sh [output_dir]
#
# Produces two files per backup:
#   neoptio_db_YYYYMMDD_HHMMSS.dump       — pg_dump (schemas + data)
#   neoptio_db_YYYYMMDD_HHMMSS.roles.sql  — pg_dumpall --roles-only (roles + passwords)
#
# Both files are needed to fully recreate the database on a fresh instance.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKUP_DIR="${1:-$SCRIPT_DIR/../backups}"

DB_HOST="${PGHOST:-localhost}"
DB_PORT="${PGPORT:-5432}"
DB_NAME="${PGDATABASE:-neoptio_db}"
DB_USER="${PGUSER:-neoptio}"

export PGPASSWORD="${PGPASSWORD:-neoptio}"

mkdir -p "$BACKUP_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DUMP_FILE="${DB_NAME}_${TIMESTAMP}.dump"
ROLES_FILE="${DB_NAME}_${TIMESTAMP}.roles.sql"

echo "==> Backing up ${DB_NAME} on ${DB_HOST}:${DB_PORT}"

# 1. Dump roles (cluster-level — not included in pg_dump)
echo "  -> Dumping cluster roles..."
pg_dumpall \
  -h "$DB_HOST" \
  -p "$DB_PORT" \
  -U "$DB_USER" \
  --roles-only \
  --file="$BACKUP_DIR/$ROLES_FILE"

echo "  -> Roles saved: $ROLES_FILE"

# 2. Dump database (schemas + data)
echo "  -> Dumping database..."
pg_dump \
  -h "$DB_HOST" \
  -p "$DB_PORT" \
  -U "$DB_USER" \
  -d "$DB_NAME" \
  --format=custom \
  --verbose \
  --file="$BACKUP_DIR/$DUMP_FILE" 2>&1 | tail -1

DUMP_SIZE=$(du -h "$BACKUP_DIR/$DUMP_FILE" | cut -f1)
ROLES_SIZE=$(du -h "$BACKUP_DIR/$ROLES_FILE" | cut -f1)

echo ""
echo "==> Backup complete:"
echo "    Data:  $DUMP_FILE ($DUMP_SIZE)"
echo "    Roles: $ROLES_FILE ($ROLES_SIZE)"
echo ""
echo "To restore on a fresh instance:"
echo "  1. psql -f $ROLES_FILE     (recreate roles)"
echo "  2. ./restore.sh $DUMP_FILE (restore data)"
