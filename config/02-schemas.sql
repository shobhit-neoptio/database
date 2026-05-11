-- Create the shared schema so Alembic migrations can target it.
-- Runs automatically on first container init (docker-entrypoint-initdb.d).

CREATE SCHEMA IF NOT EXISTS shared;

-- Grant the default superuser full access to shared schema.
GRANT ALL PRIVILEGES ON SCHEMA shared TO neoptio;
