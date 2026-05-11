# Insight CDS — Repository Overview (Database Perspective)

> **Product:** Insight CDS (Clinical Decision Support)  
> **Organization:** Neoptio  
> **Generated:** April 11, 2026

---

## What Is This Repo?

This is a **monorepo** for a clinical decision support platform focused on mental health. From a database perspective, it houses everything needed to **provision, manage, version, and operate** the platform's data stores — alongside the application services that read from and write to them.

---

## Database Landscape

The platform relies on three data stores:

### 1. PostgreSQL (Primary — Relational Data)

A **single Azure PostgreSQL Flexible Server** instance serves as the central data store for the entire platform. Key characteristics:

- **Single instance, multiple schemas** — Data is logically separated into domain-specific schemas within one database, rather than using separate databases per service.
- **Per-service database users** — Each application service connects with its own credentials under the principle of least privilege. Passwords are stored in Azure Key Vault for production and local secrets files for development.
- **Multi-tenant by design** — Every record is scoped to a tenant identifier, enforcing strict data isolation between organizations at the row level.
- **Schema-managed outside application code** — There are no ORM-driven migrations (no EF Core migrations). Schema evolution is handled entirely through SQL scripts, `pg_dump` archives, and `pg_restore` workflows maintained in a dedicated database component.
- **Reverse-scaffolded ORM entities** — Application-level entity classes (.NET / EF Core) are generated from the live database schema using scaffold scripts, keeping the database as the single source of truth for structure.

### 2. Cosmos DB (Document — Conversational Data)

Azure Cosmos DB stores conversational engine data such as session content, module definitions, and tenant configuration. A separate component in the repo manages extraction, loading, and RBAC for this store.

### 3. Azure Blob Storage (Files)

Used for binary/file storage. Locally emulated with Azurite during development.

---

## The `insight-cds-insight-database` Component

This is the **database engineering and operations toolkit** — not a runtime service. It is the central place for all PostgreSQL lifecycle operations:

- **Provisioning** — Scripts to provision Azure Flexible PostgreSQL servers and create new databases via the Azure CLI.
- **Schema management** — Create schemas, enum types, and tables in the correct dependency order.
- **User and permission management** — Create login roles and service-specific database users with scoped grants.
- **Extraction** — Pull the current schema and data from a live database using `pg_dump` archives or per-object SQL exports.
- **Restoration** — Rebuild a database from archives using `pg_restore`, with support for clean re-runs.
- **Versioning** — Maintain versioned snapshots of the full database (v1, v2, v3, ...) so new environments can be stood up from a known baseline.
- **Seed and bootstrap data** — Load reference data and initial content into fresh databases.
- **Account lifecycle** — Scripts for onboarding new customer accounts and cleaning up or deleting account data.
- **Query library** — A collection of reusable SQL queries for common operational and diagnostic tasks.
- **Database cloning and templating** — Workflows for cloning an existing database or creating reusable templates from a sample.
- **Backup** — Procedures for backing up databases.

All operations are orchestrated through an interactive shell menu (`scripts/menu.sh`) that guides the operator through each step in the correct order.

---

## How Services Access the Database

| Stack | Access Pattern |
|-------|---------------|
| **.NET services** | Entity Framework Core with Npgsql. Connection parameters come from layered config (appsettings JSON → environment variables → Azure Key Vault). |
| **Python services** | asyncpg (direct) or SQLAlchemy with asyncpg. Connection parameters from environment variables with Key Vault fallback. |

Both stacks connect to the same PostgreSQL instance with their own credentials. Connection pooling and SSL are configured per environment.

---

## Summary

From a database standpoint, this repo exists to:

1. **Define and evolve** the PostgreSQL schema that underpins the entire platform
2. **Provision and configure** database infrastructure on Azure
3. **Manage credentials and access** with per-service users and least-privilege grants
4. **Version and snapshot** the database so environments can be reproduced reliably
5. **Operate day-to-day** — onboard tenants, load data, back up, clone, and clean up
6. **Provide a reusable query library** for operational and diagnostic needs
7. **Connect application services** to the database through consistent configuration patterns across .NET and Python
