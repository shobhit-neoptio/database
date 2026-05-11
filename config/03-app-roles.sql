-- Least-privilege database roles for services.
-- Runs automatically on first container init (docker-entrypoint-initdb.d).
--
-- In production, each service connects with its own credentials
-- stored in a secrets manager. These dev passwords are intentional.

-- ── Backend application role (read/write on shared + tenant schemas) ──

DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'neoptio_app') THEN
    CREATE ROLE neoptio_app LOGIN PASSWORD 'neoptio_app_dev';
  END IF;
END $$;

GRANT CONNECT ON DATABASE neoptio_db TO neoptio_app;
GRANT USAGE ON SCHEMA shared TO neoptio_app;
GRANT USAGE, CREATE ON SCHEMA public TO neoptio_app;

ALTER DEFAULT PRIVILEGES FOR ROLE neoptio IN SCHEMA shared
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO neoptio_app;

ALTER DEFAULT PRIVILEGES FOR ROLE neoptio IN SCHEMA shared
  GRANT USAGE, SELECT ON SEQUENCES TO neoptio_app;

-- ── Read-only role for analytics / reporting ──

DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'neoptio_readonly') THEN
    CREATE ROLE neoptio_readonly LOGIN PASSWORD 'neoptio_ro_dev';
  END IF;
END $$;

GRANT CONNECT ON DATABASE neoptio_db TO neoptio_readonly;
GRANT USAGE ON SCHEMA shared TO neoptio_readonly;

ALTER DEFAULT PRIVILEGES FOR ROLE neoptio IN SCHEMA shared
  GRANT SELECT ON TABLES TO neoptio_readonly;

-- ── Migration role (DDL privileges for Alembic) ──

DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'neoptio_migrations') THEN
    CREATE ROLE neoptio_migrations LOGIN PASSWORD 'neoptio_mig_dev';
  END IF;
END $$;

GRANT CONNECT ON DATABASE neoptio_db TO neoptio_migrations;
GRANT ALL PRIVILEGES ON SCHEMA shared TO neoptio_migrations;
GRANT ALL PRIVILEGES ON SCHEMA public TO neoptio_migrations;

ALTER DEFAULT PRIVILEGES FOR ROLE neoptio IN SCHEMA shared
  GRANT ALL PRIVILEGES ON TABLES TO neoptio_migrations;

ALTER DEFAULT PRIVILEGES FOR ROLE neoptio IN SCHEMA shared
  GRANT ALL PRIVILEGES ON SEQUENCES TO neoptio_migrations;
