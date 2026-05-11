-- ┌──────────────────────────────────────────────────────────────────┐
-- │  Diagnostic Queries                                             │
-- │  Paste into psql or a SQL client connected to neoptio_db.       │
-- └──────────────────────────────────────────────────────────────────┘

-- Table sizes (all schemas, top 30)
SELECT
  schemaname || '.' || tablename AS "table",
  pg_size_pretty(pg_total_relation_size(schemaname || '.' || tablename)) AS total_size,
  pg_size_pretty(pg_relation_size(schemaname || '.' || tablename)) AS data_size,
  pg_size_pretty(
    pg_total_relation_size(schemaname || '.' || tablename)
    - pg_relation_size(schemaname || '.' || tablename)
  ) AS index_size,
  n_live_tup AS row_estimate
FROM pg_stat_user_tables
ORDER BY pg_total_relation_size(schemaname || '.' || tablename) DESC
LIMIT 30;


-- Index usage stats (detect unused indexes)
SELECT
  schemaname || '.' || relname AS "table",
  indexrelname AS "index",
  idx_scan AS scans,
  pg_size_pretty(pg_relation_size(indexrelid)) AS index_size
FROM pg_stat_user_indexes
ORDER BY idx_scan ASC, pg_relation_size(indexrelid) DESC
LIMIT 20;


-- Active connections
SELECT
  datname,
  usename,
  application_name,
  client_addr,
  state,
  query_start,
  now() - query_start AS duration,
  left(query, 80) AS query_preview
FROM pg_stat_activity
WHERE datname = current_database()
ORDER BY query_start DESC NULLS LAST;


-- Long-running queries (> 30 seconds)
SELECT
  pid,
  usename,
  now() - query_start AS duration,
  state,
  left(query, 120) AS query_preview
FROM pg_stat_activity
WHERE datname = current_database()
  AND state = 'active'
  AND now() - query_start > interval '30 seconds'
ORDER BY duration DESC;


-- Database size
SELECT
  pg_size_pretty(pg_database_size(current_database())) AS db_size;


-- Schema sizes
SELECT
  schemaname,
  count(*) AS tables,
  pg_size_pretty(sum(pg_total_relation_size(schemaname || '.' || tablename))) AS total_size
FROM pg_stat_user_tables
GROUP BY schemaname
ORDER BY sum(pg_total_relation_size(schemaname || '.' || tablename)) DESC;


-- Row counts per table in shared schema
SELECT
  tablename,
  n_live_tup AS row_estimate
FROM pg_stat_user_tables
WHERE schemaname = 'shared'
ORDER BY n_live_tup DESC;


-- Bloat estimate (tables needing VACUUM)
SELECT
  schemaname || '.' || relname AS "table",
  n_dead_tup AS dead_rows,
  n_live_tup AS live_rows,
  CASE WHEN n_live_tup > 0
    THEN round(100.0 * n_dead_tup / n_live_tup, 1)
    ELSE 0
  END AS dead_pct,
  last_vacuum,
  last_autovacuum
FROM pg_stat_user_tables
WHERE n_dead_tup > 100
ORDER BY n_dead_tup DESC
LIMIT 20;
