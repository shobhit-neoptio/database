-- ============================================================================
-- Neoptio Platform — Complete Database Schema
-- ============================================================================
--
-- This file is the single source of truth for the database design.
-- It defines every schema, table, column, constraint, index, and foreign key.
--
-- Purpose:    Reference & documentation. NOT executed directly.
--             Alembic migrations are the executable DDL.
-- Updated:    2026-04-13
--
-- Layout:
--   1. Extensions & schemas
--   2. Shared schema — identity & platform tables   (10 tables)
--   2B. Shared schema — assessment module tables    (7 tables)
--   2C. Shared schema — governance module tables    (2 tables)
--   3. Tenant schema — per-org clinical tables      (15 tables)
--
-- Naming conventions (enforced by SQLAlchemy MetaData):
--   pk_<table>                                       primary key
--   uq_<table>_<col>                                 unique constraint
--   ck_<table>_<name>                                check constraint
--   fk_<table>_<col>_<referred_table>                foreign key
--   ix_<col_label>                                   index
-- ============================================================================


-- ────────────────────────────────────────────────────────────────────────────
-- 1. EXTENSIONS & SCHEMAS
-- ────────────────────────────────────────────────────────────────────────────

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE SCHEMA IF NOT EXISTS shared;
-- Tenant schemas are created dynamically: CREATE SCHEMA tenant_<slug>;


-- ════════════════════════════════════════════════════════════════════════════
-- 2. SHARED SCHEMA — Identity, RBAC, Platform Audit
--    10 tables created by the identity module migration
-- ════════════════════════════════════════════════════════════════════════════

SET search_path TO shared;


-- ── 2.1  accounts ───────────────────────────────────────────────────────────

CREATE TABLE shared.accounts (
    id                      UUID            PRIMARY KEY,
    email                   VARCHAR(320)    NOT NULL,
    password_hash           VARCHAR(256),
    mfa_secret_enc          BYTEA,
    mfa_backup_codes_enc    BYTEA,
    auth_provider           VARCHAR(50)     NOT NULL,
    status                  VARCHAR(20)     NOT NULL,
    is_platform_admin       BOOLEAN         NOT NULL,
    failed_login_count      INTEGER         NOT NULL,
    locked_until            TIMESTAMPTZ,
    last_login_at           TIMESTAMPTZ,
    token_version           INTEGER         NOT NULL,
    created_at              TIMESTAMPTZ     NOT NULL,
    updated_at              TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_accounts_email        UNIQUE (email),
    CONSTRAINT ck_accounts_status       CHECK (status IN ('pending', 'active', 'suspended', 'deactivated'))
);


-- ── 2.2  organizations ─────────────────────────────────────────────────────

CREATE TABLE shared.organizations (
    id              UUID            PRIMARY KEY,
    name            VARCHAR(200)    NOT NULL,
    slug            VARCHAR(64)     NOT NULL,
    tier            VARCHAR(20)     NOT NULL,
    status          VARCHAR(20)     NOT NULL,
    settings        JSONB,
    is_test_org     BOOLEAN         NOT NULL,
    created_at      TIMESTAMPTZ     NOT NULL,
    updated_at      TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_organizations_slug        UNIQUE (slug),
    CONSTRAINT ck_organizations_status      CHECK (status IN ('active', 'suspended', 'deactivated')),
    CONSTRAINT ck_organizations_tier        CHECK (tier IN ('standard', 'enterprise'))
);


-- ── 2.3  platform_audit_log ────────────────────────────────────────────────
-- Platform-wide auth/account events (login, registration, etc.).
-- Org-scoped audit lives in tenant_{slug}.audit_log.

CREATE TABLE shared.platform_audit_log (
    id              UUID            PRIMARY KEY,
    account_id      UUID            REFERENCES shared.accounts(id),
    org_id          UUID            REFERENCES shared.organizations(id),
    event_type      VARCHAR(100)    NOT NULL,
    detail          JSONB,
    ip_address      INET,
    user_agent      TEXT,
    created_at      TIMESTAMPTZ     NOT NULL
);

CREATE INDEX ix_platform_audit_type_created
    ON shared.platform_audit_log (org_id, event_type, created_at);


-- ── 2.4  identifier_types ──────────────────────────────────────────────────

CREATE TABLE shared.identifier_types (
    id              UUID            PRIMARY KEY,
    org_id          UUID            REFERENCES shared.organizations(id),
    name            VARCHAR(100)    NOT NULL,
    is_required     BOOLEAN         NOT NULL,
    scope           VARCHAR(20)     NOT NULL    DEFAULT 'org',
    description     TEXT            NOT NULL    DEFAULT '',
    applies_to      VARCHAR(20)     NOT NULL    DEFAULT 'both',
    created_at      TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_identifier_types_org_id   UNIQUE (org_id, name)
);


-- ── 2.5  providers ─────────────────────────────────────────────────────────

CREATE TABLE shared.providers (
    id              UUID            PRIMARY KEY,
    account_id      UUID            NOT NULL    REFERENCES shared.accounts(id),
    first_name      VARCHAR(100)    NOT NULL,
    last_name       VARCHAR(100)    NOT NULL,
    display_name    VARCHAR(200)    NOT NULL,
    phone           VARCHAR(30)     NOT NULL,
    created_at      TIMESTAMPTZ     NOT NULL,
    updated_at      TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_providers_account_id  UNIQUE (account_id)
);


-- ── 2.6  roles ─────────────────────────────────────────────────────────────

CREATE TABLE shared.roles (
    id              UUID            PRIMARY KEY,
    org_id          UUID            NOT NULL    REFERENCES shared.organizations(id),
    name            VARCHAR(100)    NOT NULL,
    description     TEXT            NOT NULL,
    permissions     JSONB,
    is_system_role  BOOLEAN         NOT NULL,
    created_at      TIMESTAMPTZ     NOT NULL,
    updated_at      TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_roles_org_id  UNIQUE (org_id, name)
);


-- ── 2.7  invitations ───────────────────────────────────────────────────────

CREATE TABLE shared.invitations (
    id              UUID            PRIMARY KEY,
    org_id          UUID            NOT NULL    REFERENCES shared.organizations(id),
    email           VARCHAR(320)    NOT NULL,
    invited_by      UUID            NOT NULL    REFERENCES shared.providers(id),
    role_id         UUID            NOT NULL    REFERENCES shared.roles(id),
    status          VARCHAR(20)     NOT NULL,
    token_hash      VARCHAR(256)    NOT NULL,
    expires_at      TIMESTAMPTZ     NOT NULL,
    accepted_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ     NOT NULL,

    CONSTRAINT ck_invitations_status    CHECK (status IN ('pending', 'accepted', 'expired', 'revoked'))
);


-- ── 2.8  org_onboarding_invitations ────────────────────────────────────────

CREATE TABLE shared.org_onboarding_invitations (
    id              UUID            PRIMARY KEY,
    email           VARCHAR(320)    NOT NULL,
    invited_by      UUID            NOT NULL    REFERENCES shared.accounts(id),
    status          VARCHAR(20)     NOT NULL,
    token_hash      VARCHAR(256)    NOT NULL,
    expires_at      TIMESTAMPTZ     NOT NULL,
    pre_config      JSONB,
    accepted_at     TIMESTAMPTZ,
    org_id          UUID            REFERENCES shared.organizations(id),
    created_at      TIMESTAMPTZ     NOT NULL,

    CONSTRAINT ck_org_onboarding_invitations_status
        CHECK (status IN ('pending', 'accepted', 'expired', 'revoked'))
);


-- ── 2.9  org_member_roles ──────────────────────────────────────────────────
-- One row per provider-org relationship. Each provider has exactly one role
-- per org; role changes are UPDATEs, not separate assignment rows.

CREATE TABLE shared.org_member_roles (
    id              UUID            PRIMARY KEY,
    provider_id     UUID            NOT NULL    REFERENCES shared.providers(id),
    org_id          UUID            NOT NULL    REFERENCES shared.organizations(id),
    role_id         UUID            NOT NULL    REFERENCES shared.roles(id),
    assigned_by     UUID            REFERENCES shared.providers(id),
    status          VARCHAR(20)     NOT NULL,
    joined_at       TIMESTAMPTZ,
    created_at      TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_org_member_roles_provider_org   UNIQUE (provider_id, org_id),
    CONSTRAINT ck_org_member_roles_status
        CHECK (status IN ('requested', 'invited', 'active', 'suspended', 'declined', 'removed'))
);


-- ── 2.10 provider_identifiers ──────────────────────────────────────────────

CREATE TABLE shared.provider_identifiers (
    id                  UUID            PRIMARY KEY,
    member_role_id      UUID            NOT NULL    REFERENCES shared.org_member_roles(id),
    identifier_type_id  UUID            NOT NULL    REFERENCES shared.identifier_types(id),
    value               VARCHAR(500)    NOT NULL,
    created_at          TIMESTAMPTZ     NOT NULL,
    updated_at          TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_provider_identifiers_member_role_id
        UNIQUE (member_role_id, identifier_type_id)
);


-- ════════════════════════════════════════════════════════════════════════════
-- 2B. SHARED SCHEMA — Assessment Module (Clinical Model Storage)
--     7 tables created by the assessment module migration
-- ════════════════════════════════════════════════════════════════════════════


-- ── 2.11 clinical_model_versions ─────────────────────────────────────────

CREATE TABLE shared.clinical_model_versions (
    id                  UUID            PRIMARY KEY,
    model_id            TEXT            NOT NULL,
    model_name          TEXT            NOT NULL,
    version             TEXT            NOT NULL,
    status              TEXT            NOT NULL    DEFAULT 'draft',
    questions_hash      TEXT,
    algorithms_hash     TEXT,
    enumerations_hash   TEXT,
    published_at        TIMESTAMPTZ,
    published_by        UUID,
    created_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    updated_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT uq_clinical_model_versions_model_id_version
        UNIQUE (model_id, version)
);


-- ── 2.12 clinical_modules ────────────────────────────────────────────────

CREATE TABLE shared.clinical_modules (
    id                  UUID            PRIMARY KEY,
    model_version_id    UUID            NOT NULL    REFERENCES shared.clinical_model_versions(id) ON DELETE CASCADE,
    module_code         TEXT            NOT NULL,
    module_type         TEXT            NOT NULL    DEFAULT 'assessment',
    is_user_assignable  BOOLEAN         NOT NULL    DEFAULT FALSE,
    name                TEXT            NOT NULL,
    client_friendly_name TEXT,
    description         TEXT,
    estimated_duration  TEXT,

    CONSTRAINT uq_clinical_modules_version_code
        UNIQUE (model_version_id, module_code)
);


-- ── 2.13 clinical_assessments ────────────────────────────────────────────

CREATE TABLE shared.clinical_assessments (
    id                  UUID            PRIMARY KEY,
    module_id           UUID            NOT NULL    REFERENCES shared.clinical_modules(id) ON DELETE CASCADE,
    assessment_code     TEXT            NOT NULL,
    -- Free-form text label: 'L0' / 'L1' / 'L2' / 'L3' for the clinical
    -- pathway, plus 'screening' for standardized self-report instruments
    -- (PHQ-9, GAD-7, ...). Authors may extend the taxonomy without a
    -- schema migration.
    level               TEXT            NOT NULL,
    is_user_assignable  BOOLEAN         NOT NULL    DEFAULT FALSE,
    name                TEXT            NOT NULL,
    client_friendly_name TEXT,
    description         TEXT,
    estimated_duration  TEXT,
    question_graph      JSONB           NOT NULL,

    CONSTRAINT uq_clinical_assessments_module_code
        UNIQUE (module_id, assessment_code)
);


-- ── 2.14 clinical_enumerations ───────────────────────────────────────────

CREATE TABLE shared.clinical_enumerations (
    id                  UUID            PRIMARY KEY,
    model_version_id    UUID            NOT NULL    REFERENCES shared.clinical_model_versions(id) ON DELETE CASCADE,
    enumeration_type    TEXT            NOT NULL,
    language_code       TEXT            NOT NULL    DEFAULT 'en_CA',
    seq                 INTEGER         NOT NULL,
    value               TEXT            NOT NULL,
    derived_value       TEXT,
    tags                TEXT,

    CONSTRAINT uq_clinical_enumerations_type_lang_seq
        UNIQUE (model_version_id, enumeration_type, language_code, seq)
);


-- ── 2.15 clinical_algorithms ─────────────────────────────────────────────

CREATE TABLE shared.clinical_algorithms (
    id                  UUID            PRIMARY KEY,
    model_version_id    UUID            NOT NULL    REFERENCES shared.clinical_model_versions(id) ON DELETE CASCADE,
    algorithm_id        TEXT            NOT NULL,
    event               TEXT            NOT NULL,
    assessment_code     TEXT,
    finding_code        TEXT,
    priority            INTEGER,
    algorithm           JSONB           NOT NULL,    -- v1.1.0 expr AST
    description         TEXT,                       -- optional clinician-facing description
    change_control      TEXT,

    CONSTRAINT uq_clinical_algorithms_version_algo
        UNIQUE (model_version_id, algorithm_id)
);


-- ── 2.16 clinical_findings ───────────────────────────────────────────────

CREATE TABLE shared.clinical_findings (
    id                  UUID            PRIMARY KEY,
    model_version_id    UUID            NOT NULL    REFERENCES shared.clinical_model_versions(id) ON DELETE CASCADE,
    finding_code        TEXT            NOT NULL,
    name                TEXT            NOT NULL,
    dsm5tr_disorder_name TEXT,
    client_friendly_name TEXT,
    icd10_code          TEXT,
    tags                TEXT,

    CONSTRAINT uq_clinical_findings_version_code
        UNIQUE (model_version_id, finding_code)
);


-- ── 2.17 clinical_finding_relationships ──────────────────────────────────

CREATE TABLE shared.clinical_finding_relationships (
    id                      UUID            PRIMARY KEY,
    model_version_id        UUID            NOT NULL    REFERENCES shared.clinical_model_versions(id) ON DELETE CASCADE,
    source_finding_code     TEXT            NOT NULL,
    target_finding_code     TEXT            NOT NULL,
    sequence                INTEGER         NOT NULL,
    relationship_type_code  TEXT            NOT NULL,
    descriptor              TEXT,

    CONSTRAINT uq_clinical_finding_rels_src_tgt
        UNIQUE (model_version_id, source_finding_code, target_finding_code)
);


-- ════════════════════════════════════════════════════════════════════════════
-- 2C. SHARED SCHEMA — Governance Module (Report Template Management)
--     2 tables created by the governance module migration
-- ════════════════════════════════════════════════════════════════════════════


-- ── 2.18 report_templates ──────────────────────────────────────────────
-- Master record for a report template. Identity only; content lives in versions.

CREATE TABLE shared.report_templates (
    id                  UUID            PRIMARY KEY,
    code                TEXT            NOT NULL,
    name                TEXT            NOT NULL,
    description         TEXT,
    active_version_id   UUID,
    created_by          UUID            NOT NULL,
    created_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    updated_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT uq_report_templates_code UNIQUE (code)
);


-- ── 2.19 report_template_versions ──────────────────────────────────────
-- Versioned content + lifecycle for report templates.
-- Each version holds the full template content and goes through
-- the approval workflow: draft → pending_review → approved → retired.

CREATE TABLE shared.report_template_versions (
    id                  UUID            PRIMARY KEY,
    template_id         UUID            NOT NULL    REFERENCES shared.report_templates(id) ON DELETE CASCADE,

    -- Version identity
    version             TEXT            NOT NULL,
    version_number      INTEGER         NOT NULL,

    -- Classification
    template_type       TEXT            NOT NULL,
    category            TEXT,

    -- Content
    content_type        TEXT            NOT NULL    DEFAULT 'jinja2',
    content_html        TEXT,
    theme_name          TEXT                        DEFAULT 'default',
    sections_json       JSONB,
    bindings_json       JSONB,

    -- Lifecycle
    status              TEXT            NOT NULL    DEFAULT 'draft',

    -- Governance audit trail
    submitted_at        TIMESTAMPTZ,
    submitted_by        UUID,
    reviewed_at         TIMESTAMPTZ,
    reviewed_by         UUID,
    review_notes        TEXT,
    retired_at          TIMESTAMPTZ,
    retired_by          UUID,

    -- Audit
    created_by          UUID            NOT NULL,
    created_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    updated_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT uq_report_template_versions_template_version
        UNIQUE (template_id, version),
    CONSTRAINT ck_report_template_versions_valid_status
        CHECK (status IN ('draft', 'pending_review', 'approved', 'retired'))
);

CREATE INDEX ix_report_template_versions_template_id
    ON shared.report_template_versions (template_id);
CREATE INDEX ix_report_template_versions_status
    ON shared.report_template_versions (status);


-- ════════════════════════════════════════════════════════════════════════════
-- 3. TENANT SCHEMA — Per-Organization Clinical Tables
--    12 tables created in each tenant_<slug> schema
--    (1 identity audit_log + 11 clinical)
-- ════════════════════════════════════════════════════════════════════════════
--
-- Replace "tenant_<slug>" with the actual schema name (e.g. tenant_avengers).
-- These tables are created by create_tenant_schema() in the application and
-- by the clinical module Alembic migration for existing tenants.
--

-- SET search_path TO tenant_<slug>, shared;


-- ── 3.0  audit_log (tenant-scoped) ─────────────────────────────────────────
-- Org-scoped audit trail. No org_id column — tenant isolation is structural.

CREATE TABLE audit_log (
    id              UUID            PRIMARY KEY,
    account_id      UUID            REFERENCES shared.accounts(id),
    event_type      VARCHAR(100)    NOT NULL,
    detail          JSONB,
    ip_address      INET,
    user_agent      TEXT,
    care_plan_id    UUID,
    patient_visible BOOLEAN         NOT NULL    DEFAULT FALSE,
    created_at      TIMESTAMPTZ     NOT NULL
);

CREATE INDEX ix_tenant_audit_type_created
    ON audit_log (event_type, created_at);

CREATE INDEX ix_tenant_audit_account_created
    ON audit_log (account_id, created_at);


-- ── 3.1  patients ──────────────────────────────────────────────────────────

CREATE TABLE patients (
    id                      UUID            PRIMARY KEY,
    account_id              UUID            REFERENCES shared.accounts(id),
    first_name              TEXT            NOT NULL,
    last_name               TEXT            NOT NULL,
    middle_name             TEXT,
    date_of_birth           DATE,
    sex                     VARCHAR(20),
    gender_identity         TEXT,
    email                   TEXT,
    phone                   TEXT,
    language_preference     TEXT            NOT NULL    DEFAULT 'en',
    status                  VARCHAR(20)     NOT NULL    DEFAULT 'active',
    is_deceased             BOOLEAN         NOT NULL    DEFAULT FALSE,
    deceased_at             TIMESTAMPTZ,
    registration_status     VARCHAR(20)     NOT NULL    DEFAULT 'unregistered',
    data_classification     VARCHAR(20)     NOT NULL    DEFAULT 'production',
    created_by              UUID            NOT NULL,
    deleted_at              TIMESTAMPTZ,
    created_at              TIMESTAMPTZ     NOT NULL,
    updated_at              TIMESTAMPTZ     NOT NULL,

    CONSTRAINT ck_patients_status
        CHECK (status IN ('active', 'inactive')),
    CONSTRAINT ck_patients_registration_status
        CHECK (registration_status IN ('unregistered', 'invited', 'registered')),
    CONSTRAINT ck_patients_data_classification
        CHECK (data_classification IN ('production', 'synthetic', 'demo'))
);


-- ── 3.2  patient_identifiers ───────────────────────────────────────────────

CREATE TABLE patient_identifiers (
    id                  UUID            PRIMARY KEY,
    patient_id          UUID            NOT NULL    REFERENCES patients(id),
    identifier_type_id  UUID            NOT NULL    REFERENCES shared.identifier_types(id),
    value               TEXT            NOT NULL,
    created_at          TIMESTAMPTZ     NOT NULL,
    updated_at          TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_patient_identifiers_patient_id
        UNIQUE (patient_id, identifier_type_id)
);


-- ── 3.3  care_plans ────────────────────────────────────────────────────────

CREATE TABLE care_plans (
    id                      UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id              UUID            NOT NULL    REFERENCES patients(id),
    title                   TEXT            NOT NULL,
    description             JSONB,
    primary_condition       TEXT,
    severity                VARCHAR(20),
    vignette                BOOLEAN         NOT NULL    DEFAULT FALSE,
    status                  VARCHAR(20)     NOT NULL    DEFAULT 'draft',
    period_start            TIMESTAMPTZ,
    period_end              TIMESTAMPTZ,
    medical_history         JSONB,
    presenting_complaint    JSONB,
    risk_factors            JSONB,
    treatment_goals         JSONB,
    medications             JSONB,
    allergies               JSONB,
    notes                   JSONB,
    created_by              UUID            NOT NULL,
    deleted_at              TIMESTAMPTZ,
    created_at              TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    updated_at              TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT ck_care_plans_status
        CHECK (status IN ('draft', 'active', 'on_hold', 'completed', 'cancelled'))
);

CREATE INDEX ix_care_plans_patient_id ON care_plans (patient_id);


-- ── 3.4  episodes ──────────────────────────────────────────────────────────

CREATE TABLE episodes (
    id                  UUID            PRIMARY KEY,
    care_plan_id        UUID            NOT NULL    REFERENCES care_plans(id),
    title               TEXT,
    description         TEXT,
    status              VARCHAR(20)     NOT NULL    DEFAULT 'active',
    period_start        TIMESTAMPTZ,
    period_end          TIMESTAMPTZ,
    created_by          UUID            NOT NULL,
    deleted_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ     NOT NULL,
    updated_at          TIMESTAMPTZ     NOT NULL,

    CONSTRAINT ck_episodes_status
        CHECK (status IN ('planned', 'active', 'onhold', 'finished', 'cancelled', 'entered-in-error'))
);

CREATE INDEX ix_episodes_care_plan_id ON episodes (care_plan_id);


-- ── 3.5  tasks ─────────────────────────────────────────────────────────────

CREATE TABLE tasks (
    id                      UUID            PRIMARY KEY,
    episode_id              UUID            NOT NULL    REFERENCES episodes(id),
    task_type               VARCHAR(50)     NOT NULL    DEFAULT 'general',
    title                   TEXT            NOT NULL,
    description             TEXT,
    notes                   TEXT,
    assessment_instance_id  UUID,
    scheduled_at            TIMESTAMPTZ,
    started_at              TIMESTAMPTZ,
    status                  VARCHAR(20)     NOT NULL    DEFAULT 'draft',
    priority                VARCHAR(20)     NOT NULL    DEFAULT 'routine',
    assigned_to             UUID,
    due_at                  TIMESTAMPTZ,
    completed_at            TIMESTAMPTZ,
    created_by              UUID            NOT NULL,
    deleted_at              TIMESTAMPTZ,
    created_at              TIMESTAMPTZ     NOT NULL,
    updated_at              TIMESTAMPTZ     NOT NULL,

    CONSTRAINT ck_tasks_status
        CHECK (status IN ('draft', 'requested', 'accepted', 'in-progress', 'completed', 'cancelled', 'on-hold')),
    CONSTRAINT ck_tasks_priority
        CHECK (priority IN ('routine', 'urgent', 'stat'))
);

CREATE INDEX ix_tasks_episode_id      ON tasks (episode_id);
CREATE INDEX ix_tasks_assigned_to     ON tasks (assigned_to);


-- ── 3.6  care_teams ────────────────────────────────────────────────────────

CREATE TABLE care_teams (
    id                      UUID            PRIMARY KEY,
    care_plan_id            UUID            NOT NULL    REFERENCES care_plans(id),
    name                    TEXT            NOT NULL,
    status                  VARCHAR(20)     NOT NULL    DEFAULT 'active',
    managing_provider_id    UUID            NOT NULL,
    period_start            TIMESTAMPTZ     NOT NULL,
    period_end              TIMESTAMPTZ,
    created_by              UUID            NOT NULL,
    created_at              TIMESTAMPTZ     NOT NULL,
    updated_at              TIMESTAMPTZ     NOT NULL,

    CONSTRAINT ck_care_teams_status
        CHECK (status IN ('active', 'inactive', 'dissolved'))
);

CREATE INDEX ix_care_teams_care_plan_id ON care_teams (care_plan_id);


-- ── 3.7  care_team_members ─────────────────────────────────────────────────

CREATE TABLE care_team_members (
    id              UUID            PRIMARY KEY,
    care_team_id    UUID            NOT NULL    REFERENCES care_teams(id),
    provider_id     UUID            NOT NULL,
    role_in_team    VARCHAR(50),
    is_lead         BOOLEAN         NOT NULL    DEFAULT FALSE,
    responsibility  TEXT,
    period_start    TIMESTAMPTZ     NOT NULL,
    period_end      TIMESTAMPTZ,
    added_by        UUID            NOT NULL,
    added_at        TIMESTAMPTZ     NOT NULL,

    CONSTRAINT uq_care_team_members_care_team_id
        UNIQUE (care_team_id, provider_id)
);


-- ── 3.8  documents ─────────────────────────────────────────────────────────

CREATE TABLE documents (
    id                  UUID            PRIMARY KEY,
    patient_id          UUID            NOT NULL    REFERENCES patients(id),
    care_plan_id        UUID            REFERENCES care_plans(id),
    filename            TEXT            NOT NULL,
    file_type           VARCHAR(30)     NOT NULL,
    storage_path        TEXT            NOT NULL,
    document_hash       TEXT,
    document_type       VARCHAR(30)     NOT NULL    DEFAULT 'clinical_record',
    status              VARCHAR(20)     NOT NULL    DEFAULT 'pending',
    document_source     VARCHAR(20)     NOT NULL    DEFAULT 'upload',
    uploaded_by         UUID            NOT NULL,
    uploaded_at         TIMESTAMPTZ     NOT NULL,
    archived_at         TIMESTAMPTZ,
    archived_by         UUID,
    created_at          TIMESTAMPTZ     NOT NULL,
    updated_at          TIMESTAMPTZ     NOT NULL,

    CONSTRAINT ck_documents_status
        CHECK (status IN ('pending', 'uploaded', 'archived'))
);

CREATE INDEX ix_documents_patient_id ON documents (patient_id);


-- ── 3.9  care_plan_access_policies ─────────────────────────────────────────

CREATE TABLE care_plan_access_policies (
    id                              UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    care_plan_id                    UUID            REFERENCES care_plans(id),
    access_model                    VARCHAR(20)     NOT NULL    DEFAULT 'org_wide',
    break_glass_enabled             BOOLEAN         NOT NULL    DEFAULT TRUE,
    require_reason                  BOOLEAN         NOT NULL    DEFAULT TRUE,
    break_glass_duration_hours      INTEGER         NOT NULL    DEFAULT 24,
    notify_patient                  BOOLEAN         NOT NULL    DEFAULT FALSE,
    allow_revoke                    BOOLEAN         NOT NULL    DEFAULT TRUE,
    created_at                      TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    updated_at                      TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT ck_care_plan_access_policies_access_model
        CHECK (access_model IN ('org_wide', 'panel_only'))
);


-- ── 3.10 break_glass_grants ────────────────────────────────────────────────

CREATE TABLE break_glass_grants (
    id              UUID            PRIMARY KEY,
    patient_id      UUID            NOT NULL    REFERENCES patients(id),
    granted_to_id   UUID            NOT NULL,
    reason          TEXT            NOT NULL,
    granted_at      TIMESTAMPTZ     NOT NULL,
    expires_at      TIMESTAMPTZ     NOT NULL,
    revoked_at      TIMESTAMPTZ,
    revoked_by      UUID,
    created_at      TIMESTAMPTZ     NOT NULL
);

CREATE INDEX ix_break_glass_grants_patient_id       ON break_glass_grants (patient_id);
CREATE INDEX ix_break_glass_grants_granted_to_id    ON break_glass_grants (granted_to_id);


-- ── 3.11 break_glass_access_log ────────────────────────────────────────────

CREATE TABLE break_glass_access_log (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    grant_id            UUID            NOT NULL    REFERENCES break_glass_grants(id),
    requester_id        UUID            NOT NULL,
    session_start       TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    session_end         TIMESTAMPTZ,
    ip_address          INET,
    user_agent          TEXT,
    resources_accessed  JSONB,
    access_count        INTEGER         NOT NULL    DEFAULT 0,
    duration_seconds    INTEGER,
    created_at          TIMESTAMPTZ     NOT NULL    DEFAULT now()
);

CREATE INDEX ix_break_glass_access_log_grant_id
    ON break_glass_access_log (grant_id);

CREATE INDEX ix_break_glass_access_log_requester_id
    ON break_glass_access_log (requester_id);


-- ── 3.12 screening_sessions ─────────────────────────────────────────────

CREATE TABLE screening_sessions (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id             UUID            NOT NULL    REFERENCES tasks(id),
    model_version_id    UUID            NOT NULL,
    assessment_code     TEXT            NOT NULL,
    token               TEXT            NOT NULL,
    assigned_by         UUID            NOT NULL,
    parent_session_id   UUID            REFERENCES screening_sessions(id),
    status              VARCHAR(20)     NOT NULL    DEFAULT 'assigned',
    current_node_id     TEXT,
    answered_count      INTEGER         NOT NULL    DEFAULT 0,
    total_count         INTEGER,
    started_at          TIMESTAMPTZ,
    completed_at        TIMESTAMPTZ,
    deleted_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    updated_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT ck_screening_sessions_status
        CHECK (status IN ('assigned', 'in_progress', 'completed', 'interrupted', 'abandoned'))
);

CREATE UNIQUE INDEX ix_screening_sessions_token ON screening_sessions (token);
CREATE INDEX ix_screening_sessions_task_id ON screening_sessions (task_id);


-- ── 3.13 screening_responses ─────────────────────────────────────────────

CREATE TABLE screening_responses (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id          UUID            NOT NULL    REFERENCES screening_sessions(id),
    node_id             TEXT            NOT NULL,
    fact_id             TEXT            NOT NULL,
    fact_group          TEXT,
    data_type           VARCHAR(20)     NOT NULL,
    response_value      TEXT,
    score               INTEGER         NOT NULL    DEFAULT 0,    -- v1.1.0: replaces derived_value
    is_derived          BOOLEAN         NOT NULL    DEFAULT FALSE,
    derived_source      TEXT,
    sequence            INTEGER         NOT NULL,
    responded_at        TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    created_at          TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT uq_screening_responses_session_node
        UNIQUE (session_id, node_id)
);

CREATE INDEX ix_screening_responses_session_id ON screening_responses (session_id);


-- ── 3.14 screening_results ──────────────────────────────────────────────

CREATE TABLE screening_results (
    id                          UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id                  UUID            NOT NULL    REFERENCES screening_sessions(id),
    evaluations                 JSONB           NOT NULL,
    findings_positive           TEXT[],
    assessments_recommended     TEXT[],
    report                      JSONB           NOT NULL,
    evaluated_at                TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    created_at                  TIMESTAMPTZ     NOT NULL    DEFAULT now(),

    CONSTRAINT uq_screening_results_session
        UNIQUE (session_id)
);


-- ── 3.15 analytics_snapshots (Observatory — Pattern Recognition) ──────

CREATE TABLE analytics_snapshots (
    id                          UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version_id            UUID,
    time_window_start           TIMESTAMPTZ,
    time_window_end             TIMESTAMPTZ,
    patient_count               INTEGER         NOT NULL    DEFAULT 0,
    signal_count                INTEGER         NOT NULL    DEFAULT 0,
    finding_count               INTEGER         NOT NULL    DEFAULT 0,
    comorbidity_results         JSONB,
    signal_analysis_results     JSONB,
    profiling_results           JSONB,
    patient_vectors             JSONB,
    computed_at                 TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    created_at                  TIMESTAMPTZ     NOT NULL    DEFAULT now(),
    updated_at                  TIMESTAMPTZ     NOT NULL    DEFAULT now()
);
