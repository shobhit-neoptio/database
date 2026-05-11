#!/usr/bin/env bash
# Interactive database operations menu.
# Usage: ./database/scripts/menu.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DATABASE_DIR="$SCRIPT_DIR/.."
BACKEND_DIR="$DATABASE_DIR/../backend"

# ── Connection setup (prompt once at startup) ──
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║     Neoptio Database Operations          ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "  Connection defaults (press Enter to keep):"
echo ""

read -rp "  Host     [${PGHOST:-localhost}]: " input_host
DB_HOST="${input_host:-${PGHOST:-localhost}}"

read -rp "  Port     [${PGPORT:-5432}]: " input_port
DB_PORT="${input_port:-${PGPORT:-5432}}"

read -rp "  Database [${PGDATABASE:-neoptio_db}]: " input_name
DB_NAME="${input_name:-${PGDATABASE:-neoptio_db}}"

read -rp "  User     [${PGUSER:-neoptio}]: " input_user
DB_USER="${input_user:-${PGUSER:-neoptio}}"

read -rsp "  Password [****]: " input_pass
echo ""
export PGPASSWORD="${input_pass:-${PGPASSWORD:-neoptio}}"

# Export so child scripts (backup.sh, seed.sh, etc.) inherit the connection
export PGHOST="$DB_HOST"
export PGPORT="$DB_PORT"
export PGDATABASE="$DB_NAME"
export PGUSER="$DB_USER"

PSQL_OPTS="-h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME"

# Quick connection test
if ! psql $PSQL_OPTS -c "SELECT 1;" &>/dev/null; then
  echo ""
  echo "  ERROR: Cannot connect to ${DB_HOST}:${DB_PORT}/${DB_NAME} as ${DB_USER}"
  echo "  Check your credentials and that PostgreSQL is running."
  exit 1
fi

echo ""
echo "  Connected to ${DB_HOST}:${DB_PORT}/${DB_NAME} as ${DB_USER}"

show_menu() {
  echo ""
  echo "── ${DB_HOST}:${DB_PORT}/${DB_NAME} ──"
  echo ""
  echo "   1) Run Alembic migrations (shared schema)"
  echo "   2) Run tenant migrations (all schemas)"
  echo "   3) Provision new tenant"
  echo "   4) Seed data (roles + dev data)"
  echo "   5) Backup database (data + roles)"
  echo "   6) Restore database"
  echo "   7) Clone database (fresh or from backup)"
  echo "   8) List tenant schemas"
  echo "   9) Run diagnostics"
  echo "  10) Open psql shell"
  echo "   0) Exit"
  echo ""
}

activate_venv() {
  if [[ -f "$BACKEND_DIR/.venv/bin/activate" ]]; then
    source "$BACKEND_DIR/.venv/bin/activate"
  else
    echo "  WARNING: No .venv found at $BACKEND_DIR/.venv — using system Python."
  fi
}

run_alembic_shared() {
  echo "==> Running Alembic migrations (shared schema)..."
  cd "$BACKEND_DIR"
  activate_venv
  alembic upgrade head
  echo "==> Done."
}

run_tenant_migrations() {
  echo "==> Running tenant migrations..."
  cd "$BACKEND_DIR"
  activate_venv
  python -m neoptio.infrastructure.persistence.tenant_migrations
  echo "==> Done."
}

provision_tenant() {
  read -rp "Enter tenant slug: " slug
  if [[ -z "$slug" ]]; then
    echo "Error: slug cannot be empty."
    return
  fi
  "$SCRIPT_DIR/provision-tenant.sh" "$slug"
}

seed_data() {
  "$SCRIPT_DIR/seed.sh"
}

backup_database() {
  "$SCRIPT_DIR/backup.sh"
}

restore_database() {
  read -rp "Enter backup file path: " filepath
  if [[ -z "$filepath" ]]; then
    echo "Error: file path cannot be empty."
    return
  fi
  "$SCRIPT_DIR/restore.sh" "$filepath"
}

clone_database() {
  echo ""
  echo "  Clone modes:"
  echo "    a) Fresh clone (migrations + seed)"
  echo "    b) Clone from a backup file"
  echo ""
  read -rp "  Choose [a/b]: " mode
  case "$mode" in
    a) "$SCRIPT_DIR/clone.sh" ;;
    b)
      read -rp "  Enter backup file path: " filepath
      if [[ -z "$filepath" ]]; then
        echo "Error: file path cannot be empty."
        return
      fi
      "$SCRIPT_DIR/clone.sh" --from "$filepath"
      ;;
    *) echo "Invalid option." ;;
  esac
}

list_tenants() {
  echo "==> Tenant schemas:"
  psql $PSQL_OPTS -c "
    SELECT schema_name
    FROM information_schema.schemata
    WHERE schema_name LIKE 'tenant_%'
    ORDER BY schema_name;
  "
  echo ""
  echo "==> Registered organizations:"
  psql $PSQL_OPTS -c "
    SELECT slug, name, status, tier, is_test_org
    FROM shared.organizations
    ORDER BY slug;
  "
}

run_diagnostics() {
  echo "==> Database size:"
  psql $PSQL_OPTS -c "SELECT pg_size_pretty(pg_database_size(current_database())) AS db_size;"

  echo ""
  echo "==> Schema sizes:"
  psql $PSQL_OPTS -c "
    SELECT
      schemaname,
      count(*) AS tables,
      pg_size_pretty(sum(pg_total_relation_size(schemaname || '.' || relname))) AS total_size
    FROM pg_stat_user_tables
    GROUP BY schemaname
    ORDER BY sum(pg_total_relation_size(schemaname || '.' || relname)) DESC;
  "

  echo ""
  echo "==> Active connections:"
  psql $PSQL_OPTS -c "
    SELECT usename, application_name, state, count(*)
    FROM pg_stat_activity
    WHERE datname = current_database()
    GROUP BY usename, application_name, state
    ORDER BY count DESC;
  "

  echo ""
  echo "==> Row counts (shared schema):"
  psql $PSQL_OPTS -c "
    SELECT relname AS table_name, n_live_tup AS row_estimate
    FROM pg_stat_user_tables
    WHERE schemaname = 'shared'
    ORDER BY n_live_tup DESC;
  "
}

open_psql() {
  echo "==> Opening psql shell (Ctrl+D to exit)..."
  psql $PSQL_OPTS
}

# Main loop
while true; do
  show_menu
  read -rp "Choose [0-10]: " choice
  echo ""
  case "$choice" in
    1)  run_alembic_shared ;;
    2)  run_tenant_migrations ;;
    3)  provision_tenant ;;
    4)  seed_data ;;
    5)  backup_database ;;
    6)  restore_database ;;
    7)  clone_database ;;
    8)  list_tenants ;;
    9)  run_diagnostics ;;
    10) open_psql ;;
    0)  echo "Bye."; exit 0 ;;
    *)  echo "Invalid option: $choice" ;;
  esac
done
