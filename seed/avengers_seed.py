"""
Avengers seed — populates shared + tenant tables with Marvel-themed dev data.

Usage (from backend/):
    python -m database.seed.avengers_seed

Or directly:
    cd neoptio-platform && python database/seed/avengers_seed.py

Password for all accounts: Avengers@2026!
Organisation:              Avengers Initiative (slug: avengers)
Idempotent:                skips rows that already exist.
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

_backend_src = Path(__file__).resolve().parent.parent / "backend" / "src"
if str(_backend_src) not in sys.path:
    sys.path.insert(0, str(_backend_src))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from neoptio.config import settings
from neoptio.infrastructure.auth.password import hash_password
from neoptio.infrastructure.persistence.tenant import create_tenant_schema

# ---------------------------------------------------------------------------
# Deterministic UUIDs  (a0000000-0000-4000-a000-0000XXXXXXXX)
# ---------------------------------------------------------------------------

def _uid(suffix: str) -> uuid.UUID:
    return uuid.UUID(f"a0000000-0000-4000-a000-0000{suffix}")

# ── Organization ──
ORG_ID = _uid("00000100")

# ── Accounts ──
FURY_ACCOUNT     = _uid("00001001")
STARK_ACCOUNT    = _uid("00001002")
ROGERS_ACCOUNT   = _uid("00001003")
BANNER_ACCOUNT   = _uid("00001004")
ROMANOFF_ACCOUNT = _uid("00001005")
BARTON_ACCOUNT   = _uid("00001006")
THOR_ACCOUNT     = _uid("00001007")

# ── Providers ──
FURY_PROVIDER     = _uid("00002001")
STARK_PROVIDER    = _uid("00002002")
ROGERS_PROVIDER   = _uid("00002003")
BANNER_PROVIDER   = _uid("00002004")
ROMANOFF_PROVIDER = _uid("00002005")
BARTON_PROVIDER   = _uid("00002006")
THOR_PROVIDER     = _uid("00002007")

# ── Memberships ──
FURY_MEMBERSHIP     = _uid("00003001")
STARK_MEMBERSHIP    = _uid("00003002")
ROGERS_MEMBERSHIP   = _uid("00003003")
BANNER_MEMBERSHIP   = _uid("00003004")
ROMANOFF_MEMBERSHIP = _uid("00003005")
BARTON_MEMBERSHIP   = _uid("00003006")
THOR_MEMBERSHIP     = _uid("00003007")

# ── Roles ──
ROLE_ADMIN    = _uid("00004001")
ROLE_PROVIDER = _uid("00004002")
ROLE_VIEWER   = _uid("00004003")

# ── Role assignments ──
RA_FURY     = _uid("00005001")
RA_STARK    = _uid("00005002")
RA_ROGERS   = _uid("00005003")
RA_BANNER   = _uid("00005004")
RA_ROMANOFF = _uid("00005005")
RA_BARTON   = _uid("00005006")
RA_THOR     = _uid("00005007")

# ── Identifier types ──
IDTYPE_NPI   = _uid("00006001")
IDTYPE_BADGE = _uid("00006002")

# ── Provider identifiers ──
PIDID_ROGERS   = _uid("00007001")
PIDID_BANNER   = _uid("00007002")
PIDID_STARK    = _uid("00007003")
PIDID_ROMANOFF = _uid("00007004")
PIDID_BARTON   = _uid("00007005")

# ── Cross-org: Clark Kent (Justice League) as viewer in Avengers ──
def _jl_uid(suffix: str) -> uuid.UUID:
    return uuid.UUID(f"d0000000-0000-4000-a000-0000{suffix}")

KENT_ACCOUNT    = _jl_uid("00001002")  # created by JL seed
KENT_PROVIDER   = _jl_uid("00002002")  # created by JL seed
KENT_AVG_MEMBERSHIP = _uid("00003008")
RA_KENT_AVG         = _uid("00005008")

# ── Invitations ──
INV_HOPE    = _uid("0001C001")
INV_BARTON  = _uid("0001C002")
INV_DANVERS = _uid("0001C003")

# ── Audit log ──
AUDIT_1  = _uid("0001A001")
AUDIT_2  = _uid("0001A002")
AUDIT_3  = _uid("0001A003")
AUDIT_4  = _uid("0001A004")
AUDIT_5  = _uid("0001A005")
AUDIT_6  = _uid("0001A006")
AUDIT_7  = _uid("0001A007")
AUDIT_8  = _uid("0001A008")
AUDIT_9  = _uid("0001A009")
AUDIT_10 = _uid("0001A00A")
AUDIT_11 = _uid("0001A00B")
AUDIT_12 = _uid("0001A00C")
AUDIT_13 = _uid("0001A00D")
AUDIT_14 = _uid("0001A00E")
AUDIT_15 = _uid("0001A00F")

# ── Report Templates (governance) ──
# Existing legacy demo templates (kept for catalog richness; populated with
# real config_json now so they actually render via the v1 presentation
# contract).
TMPL_CLINICAL     = _uid("00020001")
TMPL_AUDIT        = _uid("00020002")
TMPL_EVIDENCE     = _uid("00020003")
TMPLV_CLINICAL_10 = _uid("00021001")
TMPLV_CLINICAL_11 = _uid("00021002")
TMPLV_AUDIT_10    = _uid("00021003")
TMPLV_EVIDENCE_10 = _uid("00021004")

# Canonical clinical_report — looked up by name by
# `governance.application.template_resolution.resolve_active_template`.
# Owned by the Avengers seed (runs first in seed.sh); the Justice League
# seed adds an org-scope override version that points at THIS template_id.
TMPL_CLINICAL_REPORT       = _uid("00020010")
TMPLV_CLINICAL_REPORT_SYS  = _uid("00021010")  # system, approved
TMPLV_CLINICAL_REPORT_AVG  = _uid("00021011")  # Avengers org override, approved
# Other system-scope templates that demonstrate distinct use-cases:
TMPL_SAFETY_BRIEF          = _uid("00020011")
TMPLV_SAFETY_BRIEF_10      = _uid("00021020")
TMPL_RESEARCH_SUMMARY      = _uid("00020012")
TMPLV_RESEARCH_SUMMARY_10  = _uid("00021030")
# Avengers-org-scope draft (patient-facing handout):
TMPL_PATIENT_FACING        = _uid("00020013")
TMPLV_PATIENT_FACING_09    = _uid("00021040")

# ── Patients (tenant-scoped) ──
PAT_PARKER   = _uid("00010001")
PAT_MAXIMOFF = _uid("00010002")
PAT_BARNES   = _uid("00010003")
PAT_LANG     = _uid("00010004")
PAT_WILSON   = _uid("00010005")
PAT_VISION   = _uid("00010006")
PAT_GAMORA   = _uid("00010007")
PAT_TCHALLA  = _uid("00010008")

# ── Patient identifiers ──
PATID_PARKER   = _uid("0001B001")
PATID_BARNES   = _uid("0001B002")
PATID_MAXIMOFF = _uid("0001B003")
PATID_LANG     = _uid("0001B004")
PATID_WILSON   = _uid("0001B005")
PATID_VISION   = _uid("0001B006")
PATID_GAMORA   = _uid("0001B007")
PATID_TCHALLA  = _uid("0001B008")

# ── Episodes ──
EP_PARKER_TRAUMA  = _uid("00011001")
EP_MAXIMOFF_COG   = _uid("00011002")
EP_BARNES_NEURO   = _uid("00011003")
EP_BARNES_PTSD    = _uid("00011004")
EP_LANG_QUANTUM   = _uid("00011005")
EP_WILSON_COUNSEL = _uid("00011006")
EP_PARKER_INJURY  = _uid("00011007")
EP_MAXIMOFF_MOOD  = _uid("00011008")
EP_BARNES_REHAB   = _uid("00011009")
EP_LANG_FOLLOWUP  = _uid("0001100A")
EP_VISION_DIAG    = _uid("0001100B")
EP_VISION_CALIB   = _uid("0001100C")
EP_GAMORA_TRAUMA  = _uid("0001100D")
EP_TCHALLA_ASSESS = _uid("0001100E")

# ── Care plans (one per episode; clinical container for patient) ──
CP_PARKER_TRAUMA  = _uid("00010501")
CP_PARKER_INJURY  = _uid("00010502")
CP_MAXIMOFF_COG   = _uid("00010503")
CP_MAXIMOFF_MOOD  = _uid("00010504")
CP_BARNES_NEURO   = _uid("00010505")
CP_BARNES_PTSD    = _uid("00010506")
CP_BARNES_REHAB   = _uid("00010507")
CP_LANG_QUANTUM   = _uid("00010508")
CP_LANG_FOLLOWUP  = _uid("00010509")
CP_WILSON_COUNSEL = _uid("0001050A")
CP_VISION_DIAG    = _uid("0001050B")
CP_VISION_CALIB   = _uid("0001050C")
CP_GAMORA_TRAUMA  = _uid("0001050D")
CP_TCHALLA_ASSESS = _uid("0001050E")

# ── Tasks ──
TSK_1  = _uid("00013001")
TSK_2  = _uid("00013002")
TSK_3  = _uid("00013003")
TSK_4  = _uid("00013004")
TSK_5  = _uid("00013005")
TSK_6  = _uid("00013006")
TSK_7  = _uid("00013007")
TSK_8  = _uid("00013008")
TSK_9  = _uid("00013009")
TSK_10 = _uid("00013010")
TSK_11 = _uid("00013011")
TSK_12 = _uid("00013012")
TSK_13 = _uid("00013013")
TSK_14 = _uid("00013014")
TSK_15 = _uid("00013015")
TSK_16 = _uid("00013016")
TSK_17 = _uid("00013017")
TSK_18 = _uid("00013018")
TSK_19 = _uid("00013019")
TSK_20 = _uid("00013020")
TSK_21 = _uid("00013021")
TSK_22 = _uid("00013022")
TSK_23 = _uid("00013023")
TSK_24 = _uid("00013024")
TSK_25 = _uid("00013025")
TSK_26 = _uid("00013026")
TSK_27 = _uid("00013027")
TSK_28 = _uid("00013028")
TSK_29 = _uid("00013029")
TSK_30 = _uid("00013030")
TSK_31 = _uid("00013031")
TSK_32 = _uid("00013032")
TSK_33 = _uid("00013033")
TSK_34 = _uid("00013034")
TSK_35 = _uid("00013035")
TSK_36 = _uid("00013036")
TSK_37 = _uid("00013037")
TSK_38 = _uid("00013038")

# ── Care teams ──
CT_PARKER        = _uid("00014001")
CT_MAXIMOFF      = _uid("00014002")
CT_BARNES_NEURO  = _uid("00014003")
CT_BARNES_PTSD   = _uid("00014004")
CT_LANG          = _uid("00014005")
CT_WILSON        = _uid("00014006")
CT_PARKER_INJURY = _uid("00014007")
CT_VISION_DIAG   = _uid("00014008")
CT_VISION_CALIB  = _uid("00014009")
CT_GAMORA        = _uid("0001400A")
CT_TCHALLA       = _uid("0001400B")

# ── Care team members ──
CTM_1  = _uid("00015001")
CTM_2  = _uid("00015002")
CTM_3  = _uid("00015003")
CTM_4  = _uid("00015004")
CTM_5  = _uid("00015005")
CTM_6  = _uid("00015006")
CTM_7  = _uid("00015007")
CTM_8  = _uid("00015008")
CTM_9  = _uid("00015009")
CTM_10 = _uid("00015010")
CTM_11 = _uid("00015011")
CTM_12 = _uid("00015012")
CTM_13 = _uid("00015013")
CTM_14 = _uid("00015014")
CTM_15 = _uid("00015015")
CTM_16 = _uid("00015016")
CTM_17 = _uid("00015017")
CTM_18 = _uid("00015018")
CTM_19 = _uid("00015019")
CTM_20 = _uid("00015020")
CTM_21 = _uid("00015021")
CTM_22 = _uid("00015022")
CTM_23 = _uid("00015023")
CTM_24 = _uid("00015024")
CTM_25 = _uid("00015025")
CTM_26 = _uid("00015026")
CTM_27 = _uid("00015027")
CTM_28 = _uid("00015028")
CTM_29 = _uid("00015029")
CTM_30 = _uid("00015030")
CTM_31 = _uid("00015031")
CTM_32 = _uid("00015032")
CTM_33 = _uid("00015033")
CTM_34 = _uid("00015034")
CTM_35 = _uid("00015035")

# ── Assessment instance IDs (external assessment links) ──
ASS_INST_PARKER_PHQ9    = _uid("0001E001")
ASS_INST_PARKER_PCL5    = _uid("0001E002")
ASS_INST_BARNES_MMSE    = _uid("0001E003")
ASS_INST_BARNES_PCL5    = _uid("0001E004")
ASS_INST_MAXIMOFF_PHQ9  = _uid("0001E005")
ASS_INST_MAXIMOFF_GAD7  = _uid("0001E006")
ASS_INST_LANG_NEURO     = _uid("0001E007")
ASS_INST_WILSON_GAD7    = _uid("0001E008")
ASS_INST_GAMORA_PHYSIO  = _uid("0001E009")
ASS_INST_VISION_COGN    = _uid("0001E00A")
ASS_INST_TCHALLA_CARDIO = _uid("0001E00B")

# ── Assessment tasks ──
TSK_A1  = _uid("00013050")
TSK_A2  = _uid("00013051")
TSK_A3  = _uid("00013052")
TSK_A4  = _uid("00013053")
TSK_A5  = _uid("00013054")
TSK_A6  = _uid("00013055")
TSK_A7  = _uid("00013056")
TSK_A8  = _uid("00013057")
TSK_A9  = _uid("00013058")
TSK_A10 = _uid("00013059")
TSK_A11 = _uid("0001305A")
TSK_A12 = _uid("0001305B")
TSK_A13 = _uid("0001305C")
TSK_A14 = _uid("0001305D")
TSK_A15 = _uid("0001305E")
TSK_A16 = _uid("0001305F")
TSK_A17 = _uid("00013060")
TSK_A18 = _uid("00013061")
TSK_A19 = _uid("00013062")
TSK_A20 = _uid("00013063")
TSK_A21 = _uid("00013064")
TSK_A22 = _uid("00013065")

# ── Assessment result documents ──
DOC_ASSESS_PARKER_PHQ9   = _uid("00019010")
DOC_ASSESS_PARKER_PCL5   = _uid("00019011")
DOC_ASSESS_BARNES_MMSE   = _uid("00019012")
DOC_ASSESS_MAXIMOFF_PHQ9 = _uid("00019013")
DOC_ASSESS_VISION_COGN   = _uid("00019014")
DOC_ASSESS_GAMORA_PHYSIO = _uid("00019015")

# ── Screening sessions ──
TSK_SS_1 = _uid("00013070")
TSK_SS_2 = _uid("00013071")
TSK_SS_3 = _uid("00013072")
SS_1 = _uid("00014001")
SS_2 = _uid("00014002")
SS_3 = _uid("00014003")

# ── Assessment audit log ──
AUDIT_16 = _uid("0001A010")
AUDIT_17 = _uid("0001A011")
AUDIT_18 = _uid("0001A012")
AUDIT_19 = _uid("0001A013")
AUDIT_20 = _uid("0001A014")

# ── Access policy ──
APOLICY = _uid("00016001")

# ── Break-glass grants ──
BG_FURY_BARNES  = _uid("00017001")
BG_STARK_VISION = _uid("00017002")

# ── Access log ──
ALOG_1  = _uid("00018001")
ALOG_2  = _uid("00018002")
ALOG_3  = _uid("00018003")
ALOG_4  = _uid("00018004")
ALOG_5  = _uid("00018005")
ALOG_6  = _uid("00018006")
ALOG_7  = _uid("00018007")
ALOG_8  = _uid("00018008")
ALOG_9  = _uid("00018009")
ALOG_10 = _uid("0001800A")

# ── Documents ──
DOC_BARNES   = _uid("00019001")
DOC_PARKER   = _uid("00019002")
DOC_MAXIMOFF = _uid("00019003")
DOC_VISION   = _uid("00019004")
DOC_GAMORA   = _uid("00019005")
DOC_TCHALLA  = _uid("00019006")

# ---------------------------------------------------------------------------
# Timestamps
# ---------------------------------------------------------------------------

NOW             = datetime.now(timezone.utc)
THREE_DAYS_AGO  = NOW - timedelta(days=3)
FIVE_DAYS_AGO   = NOW - timedelta(days=5)
ONE_WEEK_AGO    = NOW - timedelta(days=7)
TWO_WEEKS_AGO   = NOW - timedelta(days=14)
THREE_WEEKS_AGO = NOW - timedelta(days=21)
ONE_MONTH_AGO   = NOW - timedelta(days=30)
SIX_WEEKS_AGO   = NOW - timedelta(days=42)

# ---------------------------------------------------------------------------
# Permissions (must match DEFAULT_ROLES in identity services)
# ---------------------------------------------------------------------------

ALL_PERMISSIONS = [
    "view_patients", "edit_patients", "create_patients", "delete_patients",
    "manage_providers", "manage_roles", "manage_org", "view_audit_log",
    "manage_templates", "manage_assessments",
    "manage_care_teams", "manage_access_policies", "view_break_glass_log",
    "revoke_break_glass", "upload_documents", "manage_care_plans",
    "manage_episodes", "manage_tasks", "manage_clinical_models",
    "assign_assessments", "administer_assessments", "view_screening_results",
]

PROVIDER_PERMISSIONS = [
    "view_patients", "edit_patients", "create_patients",
    "manage_assessments", "manage_care_teams", "upload_documents",
    "manage_care_plans", "manage_episodes", "manage_tasks",
]

VIEWER_PERMISSIONS = ["view_patients"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _upsert(session: AsyncSession, table: str, columns: list[str], rows: list[tuple], *, schema: str = "shared") -> None:
    """Insert seed rows, refreshing all non-id columns on conflict.

    Refresh-on-conflict semantics ensure that re-running the seed truly resets
    the content for stable seed UUIDs — important when we change strings like
    care-plan titles or audit-log details across releases.
    """
    cols = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    update_targets = [c for c in columns if c != "id"]
    if update_targets:
        update_clause = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_targets)
        sql = text(
            f'INSERT INTO "{schema}"."{table}" ({cols}) '
            f"VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO UPDATE SET {update_clause}"
        )
    else:
        sql = text(
            f'INSERT INTO "{schema}"."{table}" ({cols}) '
            f"VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO NOTHING"
        )
    for row in rows:
        params = dict(zip(columns, row))
        for k, v in params.items():
            # Only auto-jsonify ``dict`` values for JSONB columns. Bare Python
            # lists are left alone so asyncpg can pass them through as native
            # PostgreSQL ARRAY values (e.g. TEXT[]). Callers that want a JSON
            # array on a JSONB column already wrap with ``json.dumps`` at the
            # call site.
            if isinstance(v, dict):
                params[k] = json.dumps(v)
        await session.execute(sql, params)


async def _tenant_upsert(session: AsyncSession, table: str, columns: list[str], rows: list[tuple]) -> None:
    """Tenant-schema variant of :func:`_upsert` with the same refresh-on-conflict
    semantics. Re-running the seed resets the content for stable IDs.
    """
    cols = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    update_targets = [c for c in columns if c != "id"]
    if update_targets:
        update_clause = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_targets)
        sql = text(
            f'INSERT INTO "{table}" ({cols}) '
            f"VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO UPDATE SET {update_clause}"
        )
    else:
        sql = text(
            f'INSERT INTO "{table}" ({cols}) '
            f"VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO NOTHING"
        )
    for row in rows:
        params = dict(zip(columns, row))
        for k, v in params.items():
            # Only auto-jsonify ``dict`` values for JSONB columns; see
            # :func:`_upsert` for the rationale.
            if isinstance(v, dict):
                params[k] = json.dumps(v)
        await session.execute(sql, params)


async def _upsert_template_versions(
    session: AsyncSession, columns: list[str], rows: list[tuple]
) -> None:
    """Upsert into ``shared.report_template_versions`` refreshing the v1
    presentation contract on every run.

    The shared :func:`_upsert` is ``ON CONFLICT (id) DO NOTHING``, which is
    fine for static seed data but actively bad for ``config_json``: any
    previously-seeded DB still has ``'{}'`` (the column default) and would
    keep degrading to ``default_fallback`` in
    ``resolve_active_template`` forever. We therefore explicitly refresh
    the presentation-contract columns whenever the row already exists.
    """
    cols = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    update_targets = [
        "config_json",
        "scope",
        "org_id",
        "status",
        "review_notes",
        "submitted_at",
        "submitted_by",
        "reviewed_at",
        "reviewed_by",
        "retired_at",
        "retired_by",
        "updated_at",
    ]
    update_clause = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_targets if c in columns)
    sql = text(
        f'INSERT INTO "shared"."report_template_versions" ({cols}) '
        f"VALUES ({placeholders}) "
        f"ON CONFLICT (id) DO UPDATE SET {update_clause}"
    )
    for row in rows:
        params = dict(zip(columns, row))
        for k, v in params.items():
            if isinstance(v, (dict, list)):
                params[k] = json.dumps(v)
        await session.execute(sql, params)


def _template_config(
    *,
    enabled_blocks: list[str],
    block_order: list[str] | None = None,
    block_config: dict | None = None,
    primary_color: str = "#0A3D62",
    accent_color: str | None = None,
    logo_url: str | None = None,
    font_family: str = "Inter",
    theme_mode: str = "auto",
    header_text: str | None = None,
    footer_text: str | None = None,
    disclaimer_html: str | None = None,
    locale: str = "en-US",
    page_size: str = "Letter",
    margin_mm: int = 18,
    include_appendix: bool = True,
    web_interactive: bool = True,
    collapse_appendix_by_default: bool = True,
) -> dict:
    """Build a TemplateConfig-shaped dict for ``config_json``.

    Mirrors :class:`neoptio.modules.governance.domain.template_config.TemplateConfig`
    by structure only; we keep this seed dict-only to avoid pulling Pydantic
    into the seed runtime. The resolver's ``_safe_parse`` will validate it.
    """
    return {
        "schema_version": "1",
        "enabled_blocks": list(enabled_blocks),
        "block_order": list(block_order or enabled_blocks),
        "block_config": dict(block_config or {}),
        "text_overrides": {
            "disclaimer_html": disclaimer_html,
            "header_text": header_text,
            "footer_text": footer_text,
        },
        "theme": {
            "primary_color": primary_color,
            "accent_color": accent_color,
            "logo_url": logo_url,
            "font_family": font_family,
            "theme_mode": theme_mode,
        },
        "locale": locale,
        "output_profiles": {
            "web": {
                "interactive": web_interactive,
                "collapse_appendix_by_default": collapse_appendix_by_default,
            },
            "pdf": {
                "page_size": page_size,
                "margin_mm": margin_mm,
                "include_appendix": include_appendix,
            },
        },
    }


# ---------------------------------------------------------------------------
# Seed functions
# ---------------------------------------------------------------------------

async def seed_shared(session: AsyncSession) -> None:
    pw_hash = hash_password("Avengers@2026!")
    jl_pw_hash = hash_password("JusticeLeague@2026!")

    # ── Organization ──
    await _upsert(session, "organizations",
        ["id", "name", "slug", "tier", "status", "is_test_org", "settings", "created_at", "updated_at"],
        [(ORG_ID, "Avengers Initiative", "avengers", "enterprise", "active", True,
          '{"timezone": "America/New_York"}', NOW, NOW)])

    # ── Accounts (7) ──
    acct_cols = ["id", "email", "password_hash", "auth_provider", "status",
                 "is_platform_admin", "failed_login_count", "token_version",
                 "last_login_at", "created_at", "updated_at"]
    accounts = [
        (FURY_ACCOUNT,     "nick.fury@avengers.dev",        pw_hash, "local", "active", True,  0, 0, THREE_DAYS_AGO,  SIX_WEEKS_AGO, NOW),
        (STARK_ACCOUNT,    "tony.stark@avengers.dev",       pw_hash, "local", "active", False, 0, 0, FIVE_DAYS_AGO,   ONE_MONTH_AGO, NOW),
        (ROGERS_ACCOUNT,   "steve.rogers@avengers.dev",     pw_hash, "local", "active", False, 0, 0, ONE_WEEK_AGO,    ONE_MONTH_AGO, NOW),
        (BANNER_ACCOUNT,   "bruce.banner@avengers.dev",     pw_hash, "local", "active", False, 0, 0, TWO_WEEKS_AGO,   ONE_MONTH_AGO, NOW),
        (ROMANOFF_ACCOUNT, "natasha.romanoff@avengers.dev", pw_hash, "local", "active", False, 0, 0, ONE_WEEK_AGO,    ONE_MONTH_AGO, NOW),
        (BARTON_ACCOUNT,   "clint.barton@avengers.dev",     pw_hash, "local", "active", False, 0, 0, THREE_WEEKS_AGO, THREE_WEEKS_AGO, NOW),
        (THOR_ACCOUNT,     "thor.odinson@avengers.dev",     pw_hash, "local", "active", False, 0, 0, None,            THREE_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "accounts", acct_cols, accounts)

    # ── Providers (7) ──
    prov_cols = ["id", "account_id", "first_name", "last_name", "display_name", "phone", "created_at", "updated_at"]
    providers = [
        (FURY_PROVIDER,     FURY_ACCOUNT,     "Nick",    "Fury",     "Director Fury",        "+1-202-555-0001", SIX_WEEKS_AGO, NOW),
        (STARK_PROVIDER,    STARK_ACCOUNT,    "Tony",    "Stark",    "Dr. Tony Stark",       "+1-212-555-0002", ONE_MONTH_AGO, NOW),
        (ROGERS_PROVIDER,   ROGERS_ACCOUNT,   "Steve",   "Rogers",   "Dr. Steve Rogers",     "+1-718-555-0003", ONE_MONTH_AGO, NOW),
        (BANNER_PROVIDER,   BANNER_ACCOUNT,   "Bruce",   "Banner",   "Dr. Bruce Banner",     "+1-646-555-0004", ONE_MONTH_AGO, NOW),
        (ROMANOFF_PROVIDER, ROMANOFF_ACCOUNT, "Natasha", "Romanoff", "Dr. Natasha Romanoff", "+1-347-555-0005", ONE_MONTH_AGO, NOW),
        (BARTON_PROVIDER,   BARTON_ACCOUNT,   "Clint",   "Barton",   "Dr. Clint Barton",     "+1-917-555-0006", THREE_WEEKS_AGO, NOW),
        (THOR_PROVIDER,     THOR_ACCOUNT,     "Thor",    "Odinson",  "Thor Odinson",         "",                THREE_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "providers", prov_cols, providers)

    # ── Cross-org stubs: ensure Clark Kent (JL) exists for membership FK ──
    # Values match justice_league_seed.py exactly so run-order doesn't matter.
    await _upsert(session, "accounts", acct_cols, [
        (KENT_ACCOUNT, "clark.kent@justiceleague.dev", jl_pw_hash, "local", "active", False, 0, 0, FIVE_DAYS_AGO, ONE_MONTH_AGO, NOW),
    ])
    await _upsert(session, "providers", prov_cols, [
        (KENT_PROVIDER, KENT_ACCOUNT, "Clark", "Kent", "Dr. Clark Kent", "+1-316-555-1002", ONE_MONTH_AGO, NOW),
    ])

    # ── Org memberships (7 native + 1 cross-org) ──
    # ── Roles (3) — must be inserted before org_member_roles ──
    role_cols = ["id", "org_id", "name", "description", "permissions", "is_system_role", "created_at", "updated_at"]
    roles = [
        (ROLE_ADMIN,    ORG_ID, "org_admin", "Full administrative access",            json.dumps(ALL_PERMISSIONS),      True, SIX_WEEKS_AGO, NOW),
        (ROLE_PROVIDER, ORG_ID, "provider",  "Clinical provider with patient access",  json.dumps(PROVIDER_PERMISSIONS), True, SIX_WEEKS_AGO, NOW),
        (ROLE_VIEWER,   ORG_ID, "viewer",    "Read-only access",                      json.dumps(VIEWER_PERMISSIONS),   True, SIX_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "roles", role_cols, roles)

    # ── Org member roles (membership + role in one row) ──
    mr_cols = ["id", "provider_id", "org_id", "role_id", "assigned_by", "status", "joined_at", "created_at"]
    member_roles = [
        (FURY_MEMBERSHIP,     FURY_PROVIDER,     ORG_ID, ROLE_ADMIN,    FURY_PROVIDER,  "active", SIX_WEEKS_AGO,   SIX_WEEKS_AGO),
        (STARK_MEMBERSHIP,    STARK_PROVIDER,    ORG_ID, ROLE_ADMIN,    FURY_PROVIDER,  "active", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (ROGERS_MEMBERSHIP,   ROGERS_PROVIDER,   ORG_ID, ROLE_PROVIDER, STARK_PROVIDER, "active", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (BANNER_MEMBERSHIP,   BANNER_PROVIDER,   ORG_ID, ROLE_PROVIDER, STARK_PROVIDER, "active", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (ROMANOFF_MEMBERSHIP, ROMANOFF_PROVIDER, ORG_ID, ROLE_PROVIDER, STARK_PROVIDER, "active", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (BARTON_MEMBERSHIP,   BARTON_PROVIDER,   ORG_ID, ROLE_PROVIDER, STARK_PROVIDER, "active", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (THOR_MEMBERSHIP,     THOR_PROVIDER,     ORG_ID, ROLE_VIEWER,   FURY_PROVIDER,  "active", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (KENT_AVG_MEMBERSHIP, KENT_PROVIDER,    ORG_ID, ROLE_VIEWER,   FURY_PROVIDER,  "active", ONE_WEEK_AGO,    ONE_WEEK_AGO),
    ]
    await _upsert(session, "org_member_roles", mr_cols, member_roles)

    # ── Identifier types (2) ──
    it_cols = ["id", "org_id", "name", "is_required", "scope", "description", "applies_to", "created_at"]
    id_types = [
        (IDTYPE_NPI,   ORG_ID, "National Provider Identifier", True,  "org", "10-digit CMS National Provider Identifier", "provider", SIX_WEEKS_AGO),
        (IDTYPE_BADGE, ORG_ID, "Staff Badge Number",           False, "org", "Internal badge ID for facility access",      "both",     SIX_WEEKS_AGO),
    ]
    await _upsert(session, "identifier_types", it_cols, id_types)

    # ── Provider identifiers (5) ──
    pi_cols = ["id", "member_role_id", "identifier_type_id", "value", "created_at", "updated_at"]
    prov_ids = [
        (PIDID_ROGERS,   ROGERS_MEMBERSHIP,   IDTYPE_NPI,   "1234567890", ONE_MONTH_AGO,   NOW),
        (PIDID_BANNER,   BANNER_MEMBERSHIP,   IDTYPE_NPI,   "0987654321", ONE_MONTH_AGO,   NOW),
        (PIDID_STARK,    STARK_MEMBERSHIP,    IDTYPE_NPI,   "1122334455", ONE_MONTH_AGO,   NOW),
        (PIDID_ROMANOFF, ROMANOFF_MEMBERSHIP, IDTYPE_BADGE, "AVG-B-0042", ONE_MONTH_AGO,   NOW),
        (PIDID_BARTON,   BARTON_MEMBERSHIP,   IDTYPE_BADGE, "AVG-B-0078", THREE_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "provider_identifiers", pi_cols, prov_ids)

    # ── Invitations (3) ──
    inv_cols = ["id", "org_id", "email", "invited_by", "role_id", "status",
                "token_hash", "expires_at", "accepted_at", "created_at"]
    invitations = [
        (INV_HOPE, ORG_ID, "hope.vandyne@avengers.dev", FURY_PROVIDER, ROLE_PROVIDER,
         "pending", "sha256_fake_token_hope_001", NOW + timedelta(days=7), None, THREE_DAYS_AGO),
        (INV_BARTON, ORG_ID, "clint.barton@avengers.dev", STARK_PROVIDER, ROLE_PROVIDER,
         "accepted", "sha256_fake_token_barton_002", ONE_MONTH_AGO, THREE_WEEKS_AGO, ONE_MONTH_AGO),
        (INV_DANVERS, ORG_ID, "carol.danvers@avengers.dev", FURY_PROVIDER, ROLE_PROVIDER,
         "expired", "sha256_fake_token_danvers_003", TWO_WEEKS_AGO, None, ONE_MONTH_AGO),
    ]
    await _upsert(session, "invitations", inv_cols, invitations)

    # ── Platform audit log (auth/account events — shared.platform_audit_log) ──
    pal_cols = ["id", "account_id", "org_id", "event_type", "detail", "ip_address", "created_at"]
    platform_audits = [
        (AUDIT_2, STARK_ACCOUNT, ORG_ID, "account_registered",
         json.dumps({"email": "tony.stark@avengers.dev"}), "10.0.0.2", ONE_MONTH_AGO),
        (AUDIT_3, ROGERS_ACCOUNT, ORG_ID, "account_registered",
         json.dumps({"email": "steve.rogers@avengers.dev"}), "10.0.0.3", ONE_MONTH_AGO),
        (AUDIT_4, ROGERS_ACCOUNT, ORG_ID, "login_success",
         json.dumps({"method": "password"}), "10.0.0.3", ONE_WEEK_AGO),
        (AUDIT_6, BANNER_ACCOUNT, ORG_ID, "account_registered",
         json.dumps({"email": "bruce.banner@avengers.dev"}), "10.0.0.4", ONE_MONTH_AGO),
        (AUDIT_7, ROMANOFF_ACCOUNT, ORG_ID, "account_registered",
         json.dumps({"email": "natasha.romanoff@avengers.dev"}), "10.0.0.5", ONE_MONTH_AGO),
        (AUDIT_8, STARK_ACCOUNT, ORG_ID, "login_success",
         json.dumps({"method": "password"}), "10.0.0.2", FIVE_DAYS_AGO),
    ]
    await _upsert(session, "platform_audit_log", pal_cols, platform_audits)

    print("  -> Shared schema seeded.")


async def seed_tenant(session: AsyncSession) -> None:
    await create_tenant_schema(session, "avengers")
    await session.flush()

    conn = await session.connection()
    await conn.execute(text('SET search_path TO "tenant_avengers", shared'))

    # ── Tenant audit log (org-scoped events — tenant_avengers.audit_log) ──
    tal_cols = [
        "id", "account_id", "event_type", "detail", "ip_address",
        "care_plan_id", "patient_visible", "created_at",
    ]
    tenant_audits = [
        (AUDIT_1, FURY_ACCOUNT, "org_created",
         json.dumps({"org_name": "Avengers Initiative — Behavioral Health"}), "10.0.0.1", None, False, SIX_WEEKS_AGO),
        (AUDIT_5, FURY_ACCOUNT, "break_glass.granted",
         json.dumps({"patient": "Bucky Barnes", "reason": "Acute trauma de-escalation — clinical lead unavailable"}),
         "10.0.0.1", CP_BARNES_NEURO, False, TWO_WEEKS_AGO),
        (AUDIT_9, FURY_ACCOUNT, "invitation_sent",
         json.dumps({"email": "hope.vandyne@avengers.dev", "role": "provider"}), "10.0.0.1", None, False, THREE_DAYS_AGO),
        (AUDIT_10, FURY_ACCOUNT, "membership_approved",
         json.dumps({"provider": "Clint Barton"}), "10.0.0.1", None, False, THREE_WEEKS_AGO),
        (AUDIT_11, ROGERS_ACCOUNT, "patient.created",
         json.dumps({"patient": "Peter Parker"}), "10.0.0.3", None, False, TWO_WEEKS_AGO),
        (AUDIT_12, BANNER_ACCOUNT, "patient.created",
         json.dumps({"patient": "Wanda Maximoff"}), "10.0.0.4", None, False, TWO_WEEKS_AGO),
        (AUDIT_13, ROGERS_ACCOUNT, "episode.created",
         json.dumps({"patient": "Peter Parker", "title": "PTSD — Combat-Related Trauma"}),
         "10.0.0.3", CP_PARKER_TRAUMA, False, TWO_WEEKS_AGO),
        (AUDIT_14, STARK_ACCOUNT, "care_team.member_added",
         json.dumps({"team": "Maximoff MDD & Grief Care Team", "member": "Tony Stark"}),
         "10.0.0.2", CP_MAXIMOFF_COG, False, TWO_WEEKS_AGO),
        (AUDIT_15, FURY_ACCOUNT, "break_glass.revoked",
         json.dumps({"patient": "Vision (synthetic test record)", "revoked_by": "Nick Fury"}),
         "10.0.0.1", CP_VISION_DIAG, False, FIVE_DAYS_AGO),
        (AUDIT_16, ROGERS_ACCOUNT, "assessment.administered",
         json.dumps({"patient": "Peter Parker", "instrument": "PHQ-9", "context": "PTSD episode follow-up"}),
         "10.0.0.3", CP_PARKER_TRAUMA, False, TWO_WEEKS_AGO),
        (AUDIT_17, ROGERS_ACCOUNT, "assessment.scored",
         json.dumps({"patient": "Peter Parker", "instrument": "PHQ-9", "score": 18, "severity": "moderately severe"}),
         "10.0.0.3", CP_PARKER_TRAUMA, False, TWO_WEEKS_AGO + timedelta(hours=1)),
        (AUDIT_18, BANNER_ACCOUNT, "assessment.administered",
         json.dumps({"patient": "James Barnes", "instrument": "PCL-5", "context": "complex PTSD baseline"}),
         "10.0.0.4", CP_BARNES_NEURO, False, ONE_MONTH_AGO + timedelta(days=1)),
        (AUDIT_19, BANNER_ACCOUNT, "assessment.completed",
         json.dumps({"patient": "Wanda Maximoff", "instrument": "PHQ-9", "score": 14, "severity": "moderate"}),
         "10.0.0.4", CP_MAXIMOFF_MOOD, False, TWO_WEEKS_AGO + timedelta(hours=2)),
        (AUDIT_20, STARK_ACCOUNT, "assessment.reviewed",
         json.dumps({"patient": "Vision (synthetic)", "instrument": "Neurocognitive Battery", "reviewer": "Tony Stark"}),
         "10.0.0.2", CP_VISION_DIAG, False, ONE_WEEK_AGO + timedelta(hours=3)),
    ]
    await _tenant_upsert(session, "audit_log", tal_cols, tenant_audits)

    # ── Patients (8) ──
    pat_cols = [
        "id", "account_id", "first_name", "last_name", "middle_name",
        "date_of_birth", "sex", "gender_identity", "email", "phone",
        "language_preference", "status", "is_deceased", "registration_status",
        "data_classification", "created_by", "created_at", "updated_at",
    ]
    patients = [
        (PAT_PARKER, None, "Peter", "Parker", "B.",
         date(2001, 8, 10), "male", "male", "peter.parker@mail.example", "+1-718-555-1001",
         "en", "active", False, "registered", "production", ROGERS_PROVIDER,
         THREE_WEEKS_AGO, NOW),
        (PAT_MAXIMOFF, None, "Wanda", "Maximoff", None,
         date(1989, 2, 10), "female", "female", "wanda.maximoff@mail.example", "+1-646-555-1002",
         "en", "active", False, "registered", "production", BANNER_PROVIDER,
         THREE_WEEKS_AGO, NOW),
        (PAT_BARNES, None, "James", "Barnes", "Buchanan",
         date(1917, 3, 10), "male", "male", "bucky.barnes@mail.example", "+1-347-555-1003",
         "en", "active", False, "registered", "production", ROGERS_PROVIDER,
         ONE_MONTH_AGO, NOW),
        (PAT_LANG, None, "Scott", "Lang", None,
         date(1979, 4, 2), "male", "male", "scott.lang@mail.example", "+1-415-555-1004",
         "en", "active", False, "registered", "production", BARTON_PROVIDER,
         TWO_WEEKS_AGO, NOW),
        (PAT_WILSON, None, "Sam", "Wilson", "T.",
         date(1978, 9, 23), "male", "male", "sam.wilson@mail.example", "+1-202-555-1005",
         "en", "active", False, "registered", "production", ROGERS_PROVIDER,
         ONE_WEEK_AGO, NOW),
        (PAT_VISION, None, "Vision", "Shade", None,
         date(1991, 5, 1), "other", "other", "vision@mail.example", "",
         "en", "active", False, "registered", "synthetic", STARK_PROVIDER,
         TWO_WEEKS_AGO, NOW),
        (PAT_GAMORA, None, "Gamora", "Zen-Whoberi", None,
         date(1984, 7, 15), "female", "female", "gamora@mail.example", "+1-310-555-1007",
         "en", "active", False, "registered", "production", ROMANOFF_PROVIDER,
         ONE_WEEK_AGO, NOW),
        (PAT_TCHALLA, None, "T'Challa", "Udaku", None,
         date(1980, 11, 29), "male", "male", "tchalla@mail.example", "+1-404-555-1008",
         "en", "active", False, "registered", "production", STARK_PROVIDER,
         FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "patients", pat_cols, patients)

    # ── Patient identifiers — MRNs for all 8 patients ──
    patid_cols = ["id", "patient_id", "identifier_type_id", "value", "created_at", "updated_at"]
    pat_ids = [
        (PATID_PARKER,   PAT_PARKER,   IDTYPE_BADGE, "AVG-MRN-001", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (PATID_BARNES,   PAT_BARNES,   IDTYPE_BADGE, "AVG-MRN-002", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (PATID_MAXIMOFF, PAT_MAXIMOFF, IDTYPE_BADGE, "AVG-MRN-003", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (PATID_LANG,     PAT_LANG,     IDTYPE_BADGE, "AVG-MRN-004", TWO_WEEKS_AGO,   TWO_WEEKS_AGO),
        (PATID_WILSON,   PAT_WILSON,   IDTYPE_BADGE, "AVG-MRN-005", ONE_WEEK_AGO,    ONE_WEEK_AGO),
        (PATID_VISION,   PAT_VISION,   IDTYPE_BADGE, "AVG-MRN-006", TWO_WEEKS_AGO,   TWO_WEEKS_AGO),
        (PATID_GAMORA,   PAT_GAMORA,   IDTYPE_BADGE, "AVG-MRN-007", ONE_WEEK_AGO,    ONE_WEEK_AGO),
        (PATID_TCHALLA,  PAT_TCHALLA,  IDTYPE_BADGE, "AVG-MRN-008", FIVE_DAYS_AGO,   FIVE_DAYS_AGO),
    ]
    await _tenant_upsert(session, "patient_identifiers", patid_cols, pat_ids)

    # ── Care plans (14) — inserted before episodes ──
    cp_cols = [
        "id", "patient_id", "title", "description", "primary_condition", "severity", "vignette", "status",
        "period_start", "period_end", "medical_history", "presenting_complaint", "risk_factors",
        "treatment_goals", "medications", "allergies", "notes", "created_by", "deleted_at",
        "created_at", "updated_at",
    ]
    _nj = None  # JSONB fields left null for seed brevity

    # Vignette persona prompt for Barnes complex-PTSD simulation
    _barnes_ptsd_desc = {
        "text": "Complex PTSD with dissociative features — trauma processing and stabilization.",
        "vignette_winter_soldier": (
            "You are James 'Bucky' Barnes, a 106-year-old former soldier who was held captive and "
            "psychologically conditioned for decades. You meet criteria for Complex PTSD with prominent "
            "dissociative features: intrusive memories and flashbacks of acts you were coerced into, "
            "nightmares about being put back into isolation, hypervigilance in crowded places, persistent "
            "shame and survivor guilt, and emotional numbness. You have difficulty trusting people and "
            "minimise your symptoms when first asked. You are engaged in trauma-focused therapy but still "
            "guarded; you speak in short sentences, avoid eye contact when discussing traumatic memories, "
            "and may briefly dissociate. Your primary source of social support is your friendship with "
            "Steve Rogers."
        ),
    }

    care_plans = [
        (CP_PARKER_TRAUMA, PAT_PARKER, "PTSD — Combat-Related Trauma",
         {"text": "Post-traumatic stress disorder following combat exposure: nightmares, hyperarousal, intrusive recall, and avoidance."},
         "PTSD (combat-related)", "moderate", False, "active",
         THREE_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, ROGERS_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (CP_PARKER_INJURY, PAT_PARKER, "Acute Stress Reaction (Resolved)",
         {"text": "Acute stress reaction with somatic complaints (sleep disturbance, tension, panic-like episodes) resolved with brief stabilization."},
         "Acute Stress Reaction", "mild", False, "completed",
         SIX_WEEKS_AGO, TWO_WEEKS_AGO, _nj, _nj, _nj, _nj, _nj, _nj, _nj, ROGERS_PROVIDER, None, SIX_WEEKS_AGO, TWO_WEEKS_AGO),
        (CP_MAXIMOFF_COG, PAT_MAXIMOFF, "Major Depressive Disorder with Complicated Grief",
         {"text": "Recurrent MDD with prominent complicated grief features following multiple losses; cognitive rumination and anhedonia."},
         "Major Depressive Disorder", "moderate", False, "active",
         THREE_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, BANNER_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (CP_MAXIMOFF_MOOD, PAT_MAXIMOFF, "Mood Stabilization Trial (On Hold)",
         {"text": "Trial of structured mood-stabilization plan paused pending psychiatric medication review."},
         "Mood disorder — stabilization", None, False, "on_hold",
         TWO_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, BANNER_PROVIDER, None, TWO_WEEKS_AGO, ONE_WEEK_AGO),
        (CP_BARNES_NEURO, PAT_BARNES, "Complex PTSD — Trauma-Focused Care",
         {"text": "Long-term trauma-focused therapy and stabilization protocol for complex PTSD with dissociative features."},
         "Complex PTSD", "severe", False, "active",
         ONE_MONTH_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, ROGERS_PROVIDER, None, ONE_MONTH_AGO, NOW),
        (CP_BARNES_PTSD, PAT_BARNES, "PTSD Management — Active Phase",
         _barnes_ptsd_desc, "PTSD (complex)", "severe", True, "active",
         ONE_MONTH_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, ROMANOFF_PROVIDER, None, ONE_MONTH_AGO, NOW),
        (CP_BARNES_REHAB, PAT_BARNES, "Trauma-Focused Stabilization Phase 1 (Completed)",
         {"text": "Phase 1 stabilization (psychoeducation, grounding, affect regulation) — completed prior to active trauma processing."},
         "PTSD — stabilization phase", None, False, "completed",
         SIX_WEEKS_AGO, THREE_WEEKS_AGO, _nj, _nj, _nj, _nj, _nj, _nj, _nj, ROGERS_PROVIDER, None, SIX_WEEKS_AGO, THREE_WEEKS_AGO),
        (CP_LANG_QUANTUM, PAT_LANG, "Reintegration & Adjustment Disorder",
         {"text": "Adjustment disorder with anxiety following extended absence and reintegration into family/work life."},
         "Adjustment Disorder with anxiety", "moderate", False, "active",
         TWO_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, BARTON_PROVIDER, None, TWO_WEEKS_AGO, NOW),
        (CP_LANG_FOLLOWUP, PAT_LANG, "Long-Term Wellness Monitoring (Draft)",
         {"text": "Planned long-term mental-health monitoring after the active reintegration phase concludes."},
         "Maintenance / wellness monitoring", None, False, "draft",
         None, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, BARTON_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (CP_WILSON_COUNSEL, PAT_WILSON, "Role-Transition & Moral Injury Counseling",
         {"text": "Adjustment counseling for role transition with secondary moral-injury features and identity integration work."},
         "Adjustment Disorder / moral injury", "mild", False, "active",
         ONE_WEEK_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, ROGERS_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (CP_VISION_DIAG, PAT_VISION, "Neurocognitive Screening (Synthetic Test Patient)",
         {"text": "Test record used for engineering validation of the neurocognitive screening flow — no real PHI."},
         "Neurocognitive screening (test)", None, False, "active",
         TWO_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, STARK_PROVIDER, None, TWO_WEEKS_AGO, NOW),
        (CP_VISION_CALIB, PAT_VISION, "Cognitive Battery Calibration (Completed, Test)",
         {"text": "Calibration run for the cognitive screening battery against synthetic responses — completed."},
         "Neurocognitive screening (calibration)", None, False, "completed",
         ONE_MONTH_AGO, TWO_WEEKS_AGO, _nj, _nj, _nj, _nj, _nj, _nj, _nj, STARK_PROVIDER, None, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        (CP_GAMORA_TRAUMA, PAT_GAMORA, "Cross-Cultural Adjustment & Trauma Counseling",
         {"text": "Adjustment counseling and trauma-informed care with attention to cultural identity and complex bereavement."},
         "Adjustment Disorder + trauma", "moderate", False, "active",
         ONE_WEEK_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, ROMANOFF_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (CP_TCHALLA_ASSESS, PAT_TCHALLA, "Bereavement & Acute Stress Counseling",
         {"text": "Grief counseling for paternal bereavement with acute stress response and sleep disturbance."},
         "Bereavement / Acute Stress", "moderate", False, "active",
         FIVE_DAYS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj, STARK_PROVIDER, None, FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "care_plans", cp_cols, care_plans)

    # ── Episodes (14) — link to care_plans ──
    ep_cols = [
        "id", "care_plan_id", "title", "description", "status",
        "period_start", "period_end", "created_by", "deleted_at", "created_at", "updated_at",
    ]
    episodes = [
        (EP_PARKER_TRAUMA, CP_PARKER_TRAUMA, "PTSD — Combat-Related Trauma",
         "Post-traumatic stress disorder: nightmares, hyperarousal, intrusive recall, and avoidance following combat exposure.",
         "active", THREE_WEEKS_AGO, None, ROGERS_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (EP_PARKER_INJURY, CP_PARKER_INJURY, "Acute Stress Reaction (Resolved)",
         "Acute stress reaction with somatic complaints — sleep disturbance, tension, panic-like episodes; resolved with brief stabilization.",
         "finished", SIX_WEEKS_AGO, TWO_WEEKS_AGO, ROGERS_PROVIDER, None, SIX_WEEKS_AGO, TWO_WEEKS_AGO),
        (EP_MAXIMOFF_COG, CP_MAXIMOFF_COG, "Major Depressive Disorder with Complicated Grief",
         "Recurrent MDD with complicated grief features: anhedonia, cognitive rumination, and intermittent passive suicidal ideation.",
         "active", THREE_WEEKS_AGO, None, BANNER_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (EP_MAXIMOFF_MOOD, CP_MAXIMOFF_MOOD, "Mood Stabilization Trial (On Hold)",
         "Structured mood-stabilization trial paused pending psychiatric medication review.",
         "onhold", TWO_WEEKS_AGO, None, BANNER_PROVIDER, None, TWO_WEEKS_AGO, ONE_WEEK_AGO),
        (EP_BARNES_NEURO, CP_BARNES_NEURO, "Complex PTSD — Trauma-Focused Care",
         "Long-term trauma-focused therapy and stabilization protocol for complex PTSD with dissociative features.",
         "active", ONE_MONTH_AGO, None, ROGERS_PROVIDER, None, ONE_MONTH_AGO, NOW),
        (EP_BARNES_PTSD, CP_BARNES_PTSD, "PTSD Management — Active Phase",
         "Active trauma processing (CPT/EMDR) plus continued grounding and stabilization work.",
         "active", ONE_MONTH_AGO, None, ROMANOFF_PROVIDER, None, ONE_MONTH_AGO, NOW),
        (EP_BARNES_REHAB, CP_BARNES_REHAB, "Trauma-Focused Stabilization Phase 1 (Completed)",
         "Phase 1 stabilization (psychoeducation, grounding, affect regulation) completed prior to active trauma processing.",
         "finished", SIX_WEEKS_AGO, THREE_WEEKS_AGO, ROGERS_PROVIDER, None, SIX_WEEKS_AGO, THREE_WEEKS_AGO),
        (EP_LANG_QUANTUM, CP_LANG_QUANTUM, "Reintegration & Adjustment Disorder",
         "Adjustment disorder with anxiety following extended absence — reintegration into family/work life.",
         "active", TWO_WEEKS_AGO, None, BARTON_PROVIDER, None, TWO_WEEKS_AGO, NOW),
        (EP_LANG_FOLLOWUP, CP_LANG_FOLLOWUP, "Long-Term Wellness Monitoring (Draft)",
         "Planned long-term mental-health monitoring schedule after the active reintegration phase concludes.",
         "planned", None, None, BARTON_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (EP_WILSON_COUNSEL, CP_WILSON_COUNSEL, "Role-Transition & Moral Injury Counseling",
         "Adjustment counseling for role transition with secondary moral-injury features and identity integration work.",
         "active", ONE_WEEK_AGO, None, ROGERS_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (EP_VISION_DIAG, CP_VISION_DIAG, "Neurocognitive Screening (Synthetic Test)",
         "Engineering validation of the neurocognitive screening flow — synthetic test record, no real PHI.",
         "active", TWO_WEEKS_AGO, None, STARK_PROVIDER, None, TWO_WEEKS_AGO, NOW),
        (EP_VISION_CALIB, CP_VISION_CALIB, "Cognitive Battery Calibration (Completed, Test)",
         "Calibration run for the cognitive screening battery against synthetic responses.",
         "finished", ONE_MONTH_AGO, TWO_WEEKS_AGO, STARK_PROVIDER, None, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        (EP_GAMORA_TRAUMA, CP_GAMORA_TRAUMA, "Cross-Cultural Adjustment & Trauma Counseling",
         "Adjustment counseling and trauma-informed care with attention to cultural identity and complex bereavement.",
         "active", ONE_WEEK_AGO, None, ROMANOFF_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (EP_TCHALLA_ASSESS, CP_TCHALLA_ASSESS, "Bereavement & Acute Stress Counseling",
         "Grief counseling for paternal bereavement with acute stress response and sleep disturbance.",
         "active", FIVE_DAYS_AGO, None, STARK_PROVIDER, None, FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "episodes", ep_cols, episodes)

    # ── Tasks (38 + 22 assessment) — episode-scoped (former encounter data folded into tasks) ──
    tsk_cols = [
        "id", "episode_id", "task_type", "title", "description",
        "notes", "assessment_instance_id", "scheduled_at", "started_at",
        "status", "priority", "assigned_to", "due_at", "completed_at",
        "created_by", "created_at", "updated_at",
    ]
    tasks = [
        # --- Parker trauma encounter 1 ---
        (TSK_1, EP_PARKER_TRAUMA, "clinical_review", "Review PTSD screening results",
         "Analyze PCL-5 scores and clinical interview findings.",
         None, None, None, None,
         "completed", "urgent", ROGERS_PROVIDER, THREE_WEEKS_AGO + timedelta(days=1), THREE_WEEKS_AGO + timedelta(hours=20),
         ROGERS_PROVIDER, THREE_WEEKS_AGO, NOW),
        (TSK_2, EP_PARKER_TRAUMA, "documentation", "Upload prior combat incident reports",
         None,
         None, None, None, None,
         "requested", "routine", BARTON_PROVIDER, NOW + timedelta(days=5), None,
         ROGERS_PROVIDER, THREE_WEEKS_AGO, NOW),

        # --- Parker trauma encounter 2 ---
        (TSK_3, EP_PARKER_TRAUMA, "clinical_review", "Prepare follow-up questionnaire",
         "Prepare PHQ-9 and PCL-5 for follow-up visit.",
         None, None, None, None,
         "requested", "routine", ROGERS_PROVIDER, NOW + timedelta(days=2), None,
         ROGERS_PROVIDER, ONE_WEEK_AGO, NOW),

        # --- Maximoff MDD + grief encounter 1 ---
        (TSK_4, EP_MAXIMOFF_COG, "clinical_review", "Review baseline depression & grief battery",
         "Analyze PHQ-9, ICG (Inventory of Complicated Grief), and clinician interview for severity & risk markers.",
         None, None, None, None,
         "in-progress", "urgent", BANNER_PROVIDER, ONE_WEEK_AGO + timedelta(days=3), None,
         BANNER_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_5, EP_MAXIMOFF_COG, "referral", "Refer for psychiatric medication consult",
         "Refer to psychiatry for SSRI/SNRI consideration given persistent MDD symptoms.",
         None, None, None, None,
         "requested", "urgent", BANNER_PROVIDER, NOW + timedelta(days=3), None,
         BANNER_PROVIDER, ONE_WEEK_AGO, NOW),

        # --- Barnes neuro encounter 1 ---
        (TSK_6, EP_BARNES_NEURO, "clinical_review", "Review neurological panel results",
         "Complete analysis of baseline neurological assessments.",
         None, None, None, None,
         "completed", "urgent", ROGERS_PROVIDER, ONE_MONTH_AGO + timedelta(days=2), ONE_MONTH_AGO + timedelta(days=1),
         ROGERS_PROVIDER, ONE_MONTH_AGO, NOW),

        # --- Barnes neuro encounter 2 ---
        (TSK_7, EP_BARNES_NEURO, "documentation", "Update rehabilitation progress notes",
         None,
         None, None, None, None,
         "completed", "routine", ROGERS_PROVIDER, TWO_WEEKS_AGO + timedelta(days=2), TWO_WEEKS_AGO + timedelta(days=1),
         ROGERS_PROVIDER, TWO_WEEKS_AGO, NOW),

        # --- Barnes PTSD encounter 3 ---
        (TSK_8, EP_BARNES_PTSD, "clinical_review", "Prepare trauma processing protocol",
         "Review CPT materials and prepare session plan.",
         None, None, None, None,
         "requested", "routine", ROMANOFF_PROVIDER, NOW + timedelta(days=4), None,
         ROMANOFF_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_9, EP_BARNES_PTSD, "consent", "Obtain informed consent for trauma therapy",
         None,
         None, None, None, None,
         "requested", "urgent", ROMANOFF_PROVIDER, NOW + timedelta(days=3), None,
         ROMANOFF_PROVIDER, ONE_WEEK_AGO, NOW),

        # --- Lang reintegration encounter 1 ---
        (TSK_10, EP_LANG_QUANTUM, "orders", "Order baseline mood / anxiety screening battery",
         "PHQ-9, GAD-7, and adjustment disorder screen at intake.",
         None, None, None, None,
         "requested", "routine", BARTON_PROVIDER, NOW + timedelta(days=1), None,
         BARTON_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_11, EP_LANG_QUANTUM, "clinical_review", "Review reintegration history & stressors",
         "Collect timeline of separation, family stressors, and prior coping strategies.",
         None, None, None, None,
         "draft", "routine", BANNER_PROVIDER, NOW + timedelta(days=5), None,
         BARTON_PROVIDER, ONE_WEEK_AGO, NOW),

        # ===== NEW TASKS =====

        # --- Wilson counseling encounter 1 ---
        (TSK_12, EP_WILSON_COUNSEL, "clinical_review", "Conduct initial counseling assessment",
         "Evaluate adjustment challenges, coping mechanisms, and support network.",
         None, None, None, None,
         "in-progress", "routine", ROGERS_PROVIDER, FIVE_DAYS_AGO + timedelta(days=3), None,
         ROGERS_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_13, EP_WILSON_COUNSEL, "documentation", "Document presenting concerns and history",
         "Record family history, military service timeline, and current stressors.",
         None, None, None, None,
         "draft", "routine", ROMANOFF_PROVIDER, NOW + timedelta(days=5), None,
         ROGERS_PROVIDER, FIVE_DAYS_AGO, NOW),
        (TSK_38, EP_WILSON_COUNSEL, "referral", "Consult with peer-support specialist",
         "Coordinate peer-support consult for role-transition and moral-injury work.",
         None, None, None, None,
         "draft", "routine", ROMANOFF_PROVIDER, NOW + timedelta(days=10), None,
         ROGERS_PROVIDER, THREE_DAYS_AGO, NOW),

        # --- Wilson counseling encounter 2 ---
        (TSK_14, EP_WILSON_COUNSEL, "clinical_review", "Prepare follow-up evaluation plan",
         "Design structured interview for progress assessment.",
         None, None, None, None,
         "requested", "routine", ROGERS_PROVIDER, NOW + timedelta(days=6), None,
         ROGERS_PROVIDER, THREE_DAYS_AGO, NOW),

        # --- Parker injury encounter 3 (finished) ---
        (TSK_15, EP_PARKER_INJURY, "clinical_review", "Review acute-stress symptom resolution",
         "Verify resolution of sleep disturbance, tension, and panic-like episodes against PHQ-9 / GAD-7 trends.",
         None, None, None, None,
         "completed", "routine", ROGERS_PROVIDER, SIX_WEEKS_AGO + timedelta(days=3), SIX_WEEKS_AGO + timedelta(days=2),
         ROGERS_PROVIDER, SIX_WEEKS_AGO, THREE_WEEKS_AGO),

        # --- Parker acute-stress closure (finished) ---
        (TSK_16, EP_PARKER_INJURY, "documentation", "Finalize discharge summary",
         "Complete episode closure documentation for acute stress reaction recovery.",
         None, None, None, None,
         "completed", "routine", BARTON_PROVIDER, THREE_WEEKS_AGO + timedelta(days=2), THREE_WEEKS_AGO + timedelta(days=1),
         BARTON_PROVIDER, THREE_WEEKS_AGO, TWO_WEEKS_AGO),

        # --- Maximoff mood encounter 2 (finished) ---
        (TSK_17, EP_MAXIMOFF_MOOD, "clinical_review", "Analyze mood-regulation trends",
         "Review PHQ-9 trends, sleep patterns, and grief-related triggers across the observation window.",
         None, None, None, None,
         "completed", "urgent", BANNER_PROVIDER, TWO_WEEKS_AGO + timedelta(days=3), TWO_WEEKS_AGO + timedelta(days=2),
         BANNER_PROVIDER, TWO_WEEKS_AGO, ONE_WEEK_AGO),

        # --- Maximoff mood encounter 3 (cancelled) ---
        (TSK_18, EP_MAXIMOFF_MOOD, "orders", "Order baseline labs for psychotropic workup",
         "Pre-medication labs (CMP, TSH) prior to SSRI initiation.",
         None, None, None, None,
         "cancelled", "routine", STARK_PROVIDER, ONE_WEEK_AGO + timedelta(days=3), None,
         BANNER_PROVIDER, ONE_WEEK_AGO, ONE_WEEK_AGO),

        # --- Barnes stabilization encounter 4 (finished) ---
        (TSK_19, EP_BARNES_REHAB, "clinical_review", "Review stabilization-phase outcomes",
         "Final review of grounding, affect-regulation, and psychoeducation milestones before transitioning to active trauma processing.",
         None, None, None, None,
         "completed", "routine", ROGERS_PROVIDER, THREE_WEEKS_AGO + timedelta(days=2), THREE_WEEKS_AGO + timedelta(days=1),
         ROGERS_PROVIDER, THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (TSK_20, EP_BARNES_REHAB, "documentation", "Archive completed stabilization records",
         "Organize and archive Phase 1 stabilization documentation.",
         None, None, None, None,
         "completed", "routine", BANNER_PROVIDER, THREE_WEEKS_AGO + timedelta(days=3), THREE_WEEKS_AGO + timedelta(days=2),
         ROGERS_PROVIDER, THREE_WEEKS_AGO, THREE_WEEKS_AGO),

        # --- Vision neurocognitive screen encounter 1 (synthetic; in-progress) ---
        (TSK_21, EP_VISION_DIAG, "clinical_review", "Analyze synthetic screening responses",
         "Validate neurocognitive screening flow against synthetic responses across all cognitive domains.",
         None, None, None, None,
         "in-progress", "stat", STARK_PROVIDER, ONE_WEEK_AGO + timedelta(days=5), None,
         STARK_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_22, EP_VISION_DIAG, "orders", "Order extended cognitive screening battery",
         "Run extended cognitive battery for QA — synthetic test patient.",
         None, None, None, None,
         "requested", "urgent", BANNER_PROVIDER, NOW + timedelta(days=3), None,
         STARK_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_23, EP_VISION_DIAG, "documentation", "Review prior screening baselines",
         "Compile and cross-reference prior synthetic-screen calibration data.",
         None, None, None, None,
         "accepted", "routine", FURY_PROVIDER, NOW + timedelta(days=7), None,
         STARK_PROVIDER, ONE_WEEK_AGO, NOW),

        # --- Vision screening follow-up (planned) ---
        (TSK_24, EP_VISION_DIAG, "follow_up", "Schedule screening-flow regression run",
         "Schedule the next regression run for the cognitive screening flow.",
         None, None, None, None,
         "draft", "routine", STARK_PROVIDER, NOW + timedelta(days=9), None,
         STARK_PROVIDER, THREE_DAYS_AGO, NOW),

        # --- Vision calibration (finished, synthetic) ---
        (TSK_25, EP_VISION_CALIB, "clinical_review", "Validate calibration results",
         "Verify cognitive-domain response curves against expected synthetic outputs.",
         None, None, None, None,
         "completed", "urgent", STARK_PROVIDER, THREE_WEEKS_AGO + timedelta(days=3), THREE_WEEKS_AGO + timedelta(days=2),
         STARK_PROVIDER, THREE_WEEKS_AGO, TWO_WEEKS_AGO),
        (TSK_26, EP_VISION_CALIB, "documentation", "Document calibration parameters",
         "Record all calibration settings and response thresholds for the synthetic battery.",
         None, None, None, None,
         "completed", "routine", BANNER_PROVIDER, THREE_WEEKS_AGO + timedelta(days=4), THREE_WEEKS_AGO + timedelta(days=3),
         STARK_PROVIDER, THREE_WEEKS_AGO, TWO_WEEKS_AGO),

        # --- Gamora cross-cultural trauma encounter 1 (in-progress) ---
        (TSK_27, EP_GAMORA_TRAUMA, "clinical_review", "Conduct trauma & cultural-history interview",
         "Structured trauma history with attention to cultural identity and complex bereavement.",
         None, None, None, None,
         "in-progress", "urgent", ROMANOFF_PROVIDER, FIVE_DAYS_AGO + timedelta(days=5), None,
         ROMANOFF_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_28, EP_GAMORA_TRAUMA, "orders", "Order baseline mood / anxiety / trauma battery",
         "PHQ-9, GAD-7, and PCL-5 at intake.",
         None, None, None, None,
         "requested", "stat", BARTON_PROVIDER, NOW + timedelta(days=2), None,
         ROMANOFF_PROVIDER, FIVE_DAYS_AGO, NOW),
        (TSK_29, EP_GAMORA_TRAUMA, "consent", "Obtain consent for trauma history interview",
         "Informed consent for trauma-focused interview and audio-recording.",
         None, None, None, None,
         "requested", "urgent", BANNER_PROVIDER, NOW + timedelta(days=3), None,
         ROMANOFF_PROVIDER, FIVE_DAYS_AGO, NOW),

        # --- T'Challa bereavement encounter 1 (planned) ---
        (TSK_30, EP_TCHALLA_ASSESS, "clinical_review", "Conduct bereavement & acute-stress evaluation",
         "Assess for complicated grief, acute stress reaction, and depressive features following paternal loss.",
         None, None, None, None,
         "requested", "urgent", STARK_PROVIDER, NOW + timedelta(days=3), None,
         STARK_PROVIDER, FIVE_DAYS_AGO, NOW),
        (TSK_31, EP_TCHALLA_ASSESS, "orders", "Order sleep, mood & anxiety screening battery",
         "ISI (sleep), PHQ-9 (mood), GAD-7 (anxiety) at intake.",
         None, None, None, None,
         "draft", "routine", ROGERS_PROVIDER, NOW + timedelta(days=5), None,
         STARK_PROVIDER, FIVE_DAYS_AGO, NOW),

        # --- Lang long-term wellness monitoring (planned) ---
        (TSK_32, EP_LANG_FOLLOWUP, "clinical_review", "Prepare long-term wellness monitoring protocol",
         "Design longitudinal mental-health check-in schedule (PHQ-9 / GAD-7 quarterly) for the next 12 months.",
         None, None, None, None,
         "requested", "routine", BARTON_PROVIDER, NOW + timedelta(days=12), None,
         BARTON_PROVIDER, THREE_DAYS_AGO, NOW),

        # --- Additional tasks on existing episodes ---
        (TSK_33, EP_PARKER_TRAUMA, "referral", "Refer for specialized PTSD therapy",
         "Coordinate with external trauma specialist for CPT referral.",
         None, None, None, None,
         "on-hold", "routine", STARK_PROVIDER, NOW + timedelta(days=14), None,
         ROGERS_PROVIDER, TWO_WEEKS_AGO, NOW),

        (TSK_34, EP_MAXIMOFF_COG, "clinical_review", "Cross-reference current PHQ-9 against baseline",
         "Compare current depression scores and grief inventory against pre-treatment baseline.",
         None, None, None, None,
         "accepted", "urgent", STARK_PROVIDER, NOW + timedelta(days=5), None,
         BANNER_PROVIDER, ONE_WEEK_AGO, NOW),

        (TSK_35, EP_BARNES_NEURO, "documentation", "Compile command-level clinical summary",
         "Prepare executive summary of complex-PTSD findings for administrative review.",
         None, None, None, None,
         "completed", "routine", FURY_PROVIDER, ONE_MONTH_AGO + timedelta(days=5), ONE_MONTH_AGO + timedelta(days=4),
         ROGERS_PROVIDER, ONE_MONTH_AGO, NOW),

        (TSK_36, EP_BARNES_PTSD, "follow_up", "Coordinate with stabilization team",
         "Align active trauma processing schedule with ongoing stabilization support.",
         None, None, None, None,
         "requested", "routine", ROGERS_PROVIDER, NOW + timedelta(days=4), None,
         ROMANOFF_PROVIDER, ONE_WEEK_AGO, NOW),

        (TSK_37, EP_LANG_QUANTUM, "consent", "Obtain consent for trauma-history interview",
         "Informed consent for structured trauma-history interview and audio-recording.",
         None, None, None, None,
         "on-hold", "urgent", BARTON_PROVIDER, NOW + timedelta(days=1), None,
         BARTON_PROVIDER, ONE_WEEK_AGO, NOW),
    ]
    await _tenant_upsert(session, "tasks", tsk_cols, tasks)

    # ── Assessment lifecycle tasks (22) ──
    assessment_tasks = [
        # ═══ Parker PHQ-9 — COMPLETED full lifecycle ═══
        (TSK_A1, EP_PARKER_TRAUMA, "assessment_admin", "Administer PHQ-9",
         "Administer Patient Health Questionnaire-9 to Peter Parker.",
         None,
         ASS_INST_PARKER_PHQ9,
         TWO_WEEKS_AGO,
         TWO_WEEKS_AGO,
         "completed", "urgent", ROGERS_PROVIDER,
         TWO_WEEKS_AGO + timedelta(hours=1), TWO_WEEKS_AGO + timedelta(minutes=45),
         ROGERS_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=1)),
        (TSK_A2, EP_PARKER_TRAUMA, "assessment_scoring", "Score PHQ-9 responses",
         "Calculate total score and severity classification from patient responses.",
         None,
         ASS_INST_PARKER_PHQ9,
         TWO_WEEKS_AGO + timedelta(hours=1),
         TWO_WEEKS_AGO + timedelta(hours=1),
         "completed", "urgent", ROGERS_PROVIDER,
         TWO_WEEKS_AGO + timedelta(hours=2), TWO_WEEKS_AGO + timedelta(hours=1, minutes=30),
         ROGERS_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=2)),
        (TSK_A3, EP_PARKER_TRAUMA, "clinical_review", "Review PHQ-9 results and formulate plan",
         "Review score (18/27 — moderately severe), compare with PCL-5, and update treatment plan.",
         None,
         ASS_INST_PARKER_PHQ9,
         TWO_WEEKS_AGO + timedelta(hours=2),
         TWO_WEEKS_AGO + timedelta(hours=2),
         "completed", "urgent", ROGERS_PROVIDER,
         TWO_WEEKS_AGO + timedelta(hours=4), TWO_WEEKS_AGO + timedelta(hours=3),
         ROGERS_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=4)),

        # ═══ Barnes PCL-5 (complex PTSD) — COMPLETED full lifecycle ═══
        (TSK_A4, EP_BARNES_NEURO, "assessment_admin", "Administer PCL-5",
         "Administer PTSD Checklist (PCL-5) for complex-PTSD baseline.",
         None,
         ASS_INST_BARNES_MMSE,
         ONE_MONTH_AGO + timedelta(days=1),
         ONE_MONTH_AGO + timedelta(days=1),
         "completed", "urgent", BANNER_PROVIDER,
         ONE_MONTH_AGO + timedelta(days=1, hours=1), ONE_MONTH_AGO + timedelta(days=1, minutes=40),
         BANNER_PROVIDER, ONE_MONTH_AGO + timedelta(days=1), ONE_MONTH_AGO + timedelta(days=1, hours=1)),
        (TSK_A5, EP_BARNES_NEURO, "assessment_scoring", "Score PCL-5 and document symptom clusters",
         "Calculate total score (52/80) and document re-experiencing, avoidance, NACM, and arousal-cluster scores.",
         None,
         ASS_INST_BARNES_MMSE,
         ONE_MONTH_AGO + timedelta(days=1, hours=1),
         ONE_MONTH_AGO + timedelta(days=1, hours=1),
         "completed", "urgent", BANNER_PROVIDER,
         ONE_MONTH_AGO + timedelta(days=1, hours=2), ONE_MONTH_AGO + timedelta(days=1, hours=1, minutes=30),
         BANNER_PROVIDER, ONE_MONTH_AGO + timedelta(days=1), ONE_MONTH_AGO + timedelta(days=1, hours=2)),
        (TSK_A6, EP_BARNES_NEURO, "referral", "Refer for trauma-focused therapy",
         "Score indicates probable PTSD. Refer to trauma-focused CBT / EMDR for active processing.",
         None,
         ASS_INST_BARNES_MMSE,
         ONE_MONTH_AGO + timedelta(days=2),
         ONE_MONTH_AGO + timedelta(days=2),
         "completed", "routine", ROGERS_PROVIDER,
         ONE_MONTH_AGO + timedelta(days=3), ONE_MONTH_AGO + timedelta(days=2),
         BANNER_PROVIDER, ONE_MONTH_AGO + timedelta(days=1), ONE_MONTH_AGO + timedelta(days=3)),

        # ═══ Maximoff PHQ-9 — COMPLETED ═══
        (TSK_A7, EP_MAXIMOFF_MOOD, "assessment_admin", "Administer PHQ-9",
         "Mood screening via PHQ-9 during MDD + grief observation period.",
         None,
         ASS_INST_MAXIMOFF_PHQ9,
         TWO_WEEKS_AGO + timedelta(hours=1),
         TWO_WEEKS_AGO + timedelta(hours=1),
         "completed", "urgent", BANNER_PROVIDER,
         TWO_WEEKS_AGO + timedelta(hours=2), TWO_WEEKS_AGO + timedelta(hours=1, minutes=20),
         BANNER_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=2)),
        (TSK_A8, EP_MAXIMOFF_MOOD, "assessment_scoring", "Score PHQ-9 and correlate with grief triggers",
         "Score: 14 (moderate). Cross-reference with documented grief triggers and sleep diary.",
         None,
         ASS_INST_MAXIMOFF_PHQ9,
         TWO_WEEKS_AGO + timedelta(hours=2),
         TWO_WEEKS_AGO + timedelta(hours=2),
         "completed", "urgent", BANNER_PROVIDER,
         TWO_WEEKS_AGO + timedelta(hours=3), TWO_WEEKS_AGO + timedelta(hours=2, minutes=30),
         BANNER_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=3)),
        (TSK_A9, EP_MAXIMOFF_MOOD, "documentation", "Document mood-trigger correlation findings",
         "Record temporal relationship between depressive episodes, grief triggers, and sleep disturbance.",
         None,
         ASS_INST_MAXIMOFF_PHQ9,
         TWO_WEEKS_AGO + timedelta(hours=3),
         TWO_WEEKS_AGO + timedelta(hours=3),
         "completed", "routine", STARK_PROVIDER,
         TWO_WEEKS_AGO + timedelta(days=1), TWO_WEEKS_AGO + timedelta(hours=6),
         BANNER_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(days=1)),

        # ═══ Lang adjustment-disorder battery — IN-PROGRESS (administered, awaiting scoring) ═══
        (TSK_A10, EP_LANG_QUANTUM, "assessment_admin", "Administer GAD-7 + adjustment-disorder screen",
         "Standardized GAD-7 plus adjustment-disorder screening at intake for reintegration episode.",
         None,
         ASS_INST_LANG_NEURO,
         ONE_WEEK_AGO + timedelta(days=1),
         ONE_WEEK_AGO + timedelta(days=1),
         "completed", "routine", BARTON_PROVIDER,
         ONE_WEEK_AGO + timedelta(days=1, hours=2), ONE_WEEK_AGO + timedelta(days=1, hours=1, minutes=30),
         BARTON_PROVIDER, ONE_WEEK_AGO, ONE_WEEK_AGO + timedelta(days=1, hours=2)),
        (TSK_A11, EP_LANG_QUANTUM, "assessment_scoring", "Score GAD-7 + adjustment-disorder screen",
         "Process anxiety severity and adjustment-disorder criteria scoring.",
         None,
         ASS_INST_LANG_NEURO,
         ONE_WEEK_AGO + timedelta(days=1, hours=1),
         ONE_WEEK_AGO + timedelta(days=1, hours=1),
         "in-progress", "routine", BANNER_PROVIDER,
         NOW + timedelta(days=1), None,
         BARTON_PROVIDER, ONE_WEEK_AGO + timedelta(days=1), NOW),
        (TSK_A12, EP_LANG_QUANTUM, "clinical_review", "Review screening results",
         "Interpret scores in context of reintegration stressors and family/work history.",
         None,
         ASS_INST_LANG_NEURO,
         None,
         None,
         "requested", "routine", BARTON_PROVIDER,
         NOW + timedelta(days=3), None,
         BARTON_PROVIDER, ONE_WEEK_AGO + timedelta(days=1), NOW),

        # ═══ Wilson GAD-7 — IN-PROGRESS (administered, scoring pending) ═══
        (TSK_A13, EP_WILSON_COUNSEL, "assessment_admin", "Administer GAD-7",
         "Generalized Anxiety Disorder 7-item scale during counseling session.",
         None,
         ASS_INST_WILSON_GAD7,
         THREE_DAYS_AGO,
         THREE_DAYS_AGO,
         "completed", "routine", ROGERS_PROVIDER,
         THREE_DAYS_AGO + timedelta(hours=1), THREE_DAYS_AGO + timedelta(minutes=30),
         ROGERS_PROVIDER, THREE_DAYS_AGO, THREE_DAYS_AGO + timedelta(hours=1)),
        (TSK_A14, EP_WILSON_COUNSEL, "assessment_scoring", "Score GAD-7 responses",
         "Calculate total score and anxiety severity level.",
         None,
         ASS_INST_WILSON_GAD7,
         THREE_DAYS_AGO + timedelta(hours=1),
         THREE_DAYS_AGO + timedelta(hours=1),
         "in-progress", "routine", ROGERS_PROVIDER,
         NOW + timedelta(days=1), None,
         ROGERS_PROVIDER, THREE_DAYS_AGO, NOW),
        (TSK_A15, EP_WILSON_COUNSEL, "clinical_review", "Review anxiety assessment and update plan",
         "Integrate GAD-7 results into transition counseling treatment plan.",
         None,
         ASS_INST_WILSON_GAD7,
         None,
         None,
         "draft", "routine", ROMANOFF_PROVIDER,
         NOW + timedelta(days=3), None,
         ROGERS_PROVIDER, THREE_DAYS_AGO, NOW),

        # ═══ Gamora cross-cultural trauma battery — IN-PROGRESS (collecting data) ═══
        (TSK_A16, EP_GAMORA_TRAUMA, "assessment_admin", "Conduct trauma & cultural-history interview",
         "Structured trauma history interview with cultural-identity formulation; baseline PCL-5 and PHQ-9.",
         None,
         ASS_INST_GAMORA_PHYSIO,
         THREE_DAYS_AGO,
         THREE_DAYS_AGO,
         "in-progress", "stat", ROMANOFF_PROVIDER,
         THREE_DAYS_AGO + timedelta(days=1), None,
         ROMANOFF_PROVIDER, FIVE_DAYS_AGO, NOW),
        (TSK_A17, EP_GAMORA_TRAUMA, "orders", "Order baseline mood / anxiety / trauma battery",
         "PHQ-9, GAD-7, PCL-5 plus cultural-formulation interview supplements.",
         None,
         ASS_INST_GAMORA_PHYSIO,
         None,
         None,
         "requested", "urgent", BARTON_PROVIDER,
         NOW + timedelta(days=2), None,
         ROMANOFF_PROVIDER, THREE_DAYS_AGO, NOW),

        # ═══ Vision synthetic cognitive battery — COMPLETED (test patient) ═══
        (TSK_A18, EP_VISION_DIAG, "assessment_admin", "Execute synthetic cognitive battery",
         "Run the full cognitive screening battery against synthetic responses for QA validation.",
         None,
         ASS_INST_VISION_COGN,
         ONE_WEEK_AGO + timedelta(days=1),
         ONE_WEEK_AGO + timedelta(days=1),
         "completed", "urgent", STARK_PROVIDER,
         ONE_WEEK_AGO + timedelta(days=1, hours=2),
         ONE_WEEK_AGO + timedelta(days=1, hours=1, minutes=45),
         STARK_PROVIDER, ONE_WEEK_AGO, ONE_WEEK_AGO + timedelta(days=1, hours=2)),
        (TSK_A19, EP_VISION_DIAG, "assessment_scoring", "Analyze cognitive-domain scores",
         "Process synthetic-responder results across cognitive domains. Compare against last calibration baseline.",
         None,
         ASS_INST_VISION_COGN,
         ONE_WEEK_AGO + timedelta(days=1, hours=2),
         ONE_WEEK_AGO + timedelta(days=1, hours=2),
         "completed", "urgent", STARK_PROVIDER,
         ONE_WEEK_AGO + timedelta(days=1, hours=4),
         ONE_WEEK_AGO + timedelta(days=1, hours=3),
         STARK_PROVIDER, ONE_WEEK_AGO + timedelta(days=1), ONE_WEEK_AGO + timedelta(days=1, hours=4)),
        (TSK_A20, EP_VISION_DIAG, "clinical_review", "Review screening-flow regression findings",
         "Reviewed synthetic regression results — flag any unexpected drift before next release.",
         None,
         ASS_INST_VISION_COGN,
         ONE_WEEK_AGO + timedelta(days=1, hours=4),
         ONE_WEEK_AGO + timedelta(days=1, hours=4),
         "completed", "stat", STARK_PROVIDER,
         ONE_WEEK_AGO + timedelta(days=2), ONE_WEEK_AGO + timedelta(days=1, hours=6),
         STARK_PROVIDER, ONE_WEEK_AGO + timedelta(days=1), ONE_WEEK_AGO + timedelta(days=2)),

        # ═══ T'Challa bereavement battery — PLANNED (not yet started) ═══
        (TSK_A21, EP_TCHALLA_ASSESS, "assessment_admin", "Administer bereavement & acute-stress battery",
         "Inventory of Complicated Grief (ICG) plus PHQ-9, GAD-7, and ISI for sleep.",
         None,
         ASS_INST_TCHALLA_CARDIO,
         NOW + timedelta(days=2),
         None,
         "requested", "urgent", STARK_PROVIDER,
         NOW + timedelta(days=2), None,
         STARK_PROVIDER, THREE_DAYS_AGO, NOW),
        (TSK_A22, EP_TCHALLA_ASSESS, "assessment_scoring", "Score bereavement assessment results",
         "Score ICG, PHQ-9, GAD-7 and document acute-stress symptom clusters.",
         None,
         ASS_INST_TCHALLA_CARDIO,
         None,
         None,
         "draft", "routine", ROGERS_PROVIDER,
         NOW + timedelta(days=4), None,
         STARK_PROVIDER, THREE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "tasks", tsk_cols, assessment_tasks)

    # ── Care teams (11) — scoped to care plans ──
    ct_cols = ["id", "care_plan_id", "name", "status", "managing_provider_id",
               "period_start", "created_by", "created_at", "updated_at"]
    care_teams = [
        (CT_PARKER, CP_PARKER_TRAUMA, "Parker PTSD Care Team",
         "active", ROGERS_PROVIDER, THREE_WEEKS_AGO, ROGERS_PROVIDER, THREE_WEEKS_AGO, NOW),
        (CT_MAXIMOFF, CP_MAXIMOFF_COG, "Maximoff MDD & Grief Care Team",
         "active", BANNER_PROVIDER, THREE_WEEKS_AGO, BANNER_PROVIDER, THREE_WEEKS_AGO, NOW),
        (CT_BARNES_NEURO, CP_BARNES_NEURO, "Barnes Complex-PTSD Care Team",
         "active", ROGERS_PROVIDER, ONE_MONTH_AGO, ROGERS_PROVIDER, ONE_MONTH_AGO, NOW),
        (CT_BARNES_PTSD, CP_BARNES_PTSD, "Barnes Trauma-Processing Team",
         "active", ROMANOFF_PROVIDER, ONE_MONTH_AGO, ROMANOFF_PROVIDER, ONE_MONTH_AGO, NOW),
        (CT_LANG, CP_LANG_QUANTUM, "Lang Reintegration Counseling Team",
         "active", BARTON_PROVIDER, TWO_WEEKS_AGO, BARTON_PROVIDER, TWO_WEEKS_AGO, NOW),
        (CT_WILSON, CP_WILSON_COUNSEL, "Wilson Role-Transition Counseling Team",
         "active", ROGERS_PROVIDER, ONE_WEEK_AGO, ROGERS_PROVIDER, ONE_WEEK_AGO, NOW),
        (CT_PARKER_INJURY, CP_PARKER_INJURY, "Parker Acute-Stress Recovery Team",
         "dissolved", ROGERS_PROVIDER, SIX_WEEKS_AGO, ROGERS_PROVIDER, SIX_WEEKS_AGO, TWO_WEEKS_AGO),
        (CT_VISION_DIAG, CP_VISION_DIAG, "Vision Neurocognitive Screening Team (Test)",
         "active", STARK_PROVIDER, TWO_WEEKS_AGO, STARK_PROVIDER, TWO_WEEKS_AGO, NOW),
        (CT_VISION_CALIB, CP_VISION_CALIB, "Vision Cognitive Battery Team (Test)",
         "dissolved", STARK_PROVIDER, ONE_MONTH_AGO, STARK_PROVIDER, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        (CT_GAMORA, CP_GAMORA_TRAUMA, "Gamora Cross-Cultural Trauma Team",
         "active", ROMANOFF_PROVIDER, ONE_WEEK_AGO, ROMANOFF_PROVIDER, ONE_WEEK_AGO, NOW),
        (CT_TCHALLA, CP_TCHALLA_ASSESS, "T'Challa Bereavement Counseling Team",
         "active", STARK_PROVIDER, FIVE_DAYS_AGO, STARK_PROVIDER, FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "care_teams", ct_cols, care_teams)

    # ── Care team members (35) ──
    ctm_cols = [
        "id", "care_team_id", "provider_id", "role_in_team", "is_lead", "responsibility",
        "period_start", "added_by", "added_at",
    ]
    members = [
        # Parker PTSD: Rogers (lead) + Barton + Fury (admin)
        (CTM_1,  CT_PARKER, ROGERS_PROVIDER, "primary_physician", True,
         "Clinical lead — combat-related PTSD", THREE_WEEKS_AGO, ROGERS_PROVIDER, THREE_WEEKS_AGO),
        (CTM_2,  CT_PARKER, BARTON_PROVIDER, "support_clinician", False,
         "Adjunct assessments and documentation", THREE_WEEKS_AGO, ROGERS_PROVIDER, THREE_WEEKS_AGO),
        (CTM_11, CT_PARKER, FURY_PROVIDER,   "administrative_lead", False,
         "Oversight and compliance", THREE_WEEKS_AGO, FURY_PROVIDER,   THREE_WEEKS_AGO),

        # Maximoff MDD + grief: Banner (lead) + Stark
        (CTM_3,  CT_MAXIMOFF, BANNER_PROVIDER, "primary_physician", True,
         "Lead — MDD & complicated grief", THREE_WEEKS_AGO, BANNER_PROVIDER, THREE_WEEKS_AGO),
        (CTM_4,  CT_MAXIMOFF, STARK_PROVIDER,  "consulting_specialist", False,
         "Pharmacology consult", THREE_WEEKS_AGO, BANNER_PROVIDER, THREE_WEEKS_AGO),

        # Barnes complex PTSD: Rogers (lead) + Banner + Fury (admin)
        (CTM_5,  CT_BARNES_NEURO, ROGERS_PROVIDER, "primary_physician", True,
         "Complex-PTSD lead", ONE_MONTH_AGO, ROGERS_PROVIDER, ONE_MONTH_AGO),
        (CTM_6,  CT_BARNES_NEURO, BANNER_PROVIDER, "specialist", False,
         "Psychiatry specialty input", ONE_MONTH_AGO, ROGERS_PROVIDER, ONE_MONTH_AGO),
        (CTM_12, CT_BARNES_NEURO, FURY_PROVIDER,   "administrative_lead", False,
         "Command oversight", ONE_MONTH_AGO, FURY_PROVIDER,   ONE_MONTH_AGO),

        # Barnes trauma processing: Romanoff (lead) + Rogers
        (CTM_7,  CT_BARNES_PTSD, ROMANOFF_PROVIDER, "primary_physician", True,
         "Trauma-processing lead", ONE_MONTH_AGO, ROMANOFF_PROVIDER, ONE_MONTH_AGO),
        (CTM_8,  CT_BARNES_PTSD, ROGERS_PROVIDER,   "support_clinician", False,
         "Co-treatment and coordination", ONE_MONTH_AGO, ROMANOFF_PROVIDER, ONE_MONTH_AGO),

        # Lang reintegration counseling: Barton (lead) + Banner
        (CTM_9,  CT_LANG, BARTON_PROVIDER, "primary_physician", True,
         "Reintegration counseling lead", TWO_WEEKS_AGO, BARTON_PROVIDER, TWO_WEEKS_AGO),
        (CTM_10, CT_LANG, BANNER_PROVIDER, "specialist", False,
         "Mood / anxiety screening", TWO_WEEKS_AGO, BARTON_PROVIDER, TWO_WEEKS_AGO),

        # Wilson role-transition counseling: Rogers (lead) + Romanoff
        (CTM_13, CT_WILSON, ROGERS_PROVIDER,   "primary_physician", True,
         "Counseling lead", ONE_WEEK_AGO, ROGERS_PROVIDER,   ONE_WEEK_AGO),
        (CTM_14, CT_WILSON, ROMANOFF_PROVIDER, "support_clinician", False,
         "Therapeutic support", ONE_WEEK_AGO, ROGERS_PROVIDER,   ONE_WEEK_AGO),

        # Parker acute-stress (dissolved): Rogers + Barton
        (CTM_15, CT_PARKER_INJURY, ROGERS_PROVIDER, "primary_physician", True,
         "Acute-stress recovery lead", SIX_WEEKS_AGO, ROGERS_PROVIDER, SIX_WEEKS_AGO),
        (CTM_16, CT_PARKER_INJURY, BARTON_PROVIDER, "support_clinician", False,
         "Acute-stress support", SIX_WEEKS_AGO, ROGERS_PROVIDER, SIX_WEEKS_AGO),

        # Vision neurocognitive screen (test): Stark (lead) + Banner
        (CTM_17, CT_VISION_DIAG, STARK_PROVIDER,  "primary_physician", True,
         "Synthetic-screening test lead", TWO_WEEKS_AGO, STARK_PROVIDER, TWO_WEEKS_AGO),
        (CTM_18, CT_VISION_DIAG, BANNER_PROVIDER, "specialist", False,
         "Cognitive screening QA", TWO_WEEKS_AGO, STARK_PROVIDER, TWO_WEEKS_AGO),

        # Vision calibration (dissolved, test): Stark + Banner
        (CTM_19, CT_VISION_CALIB, STARK_PROVIDER,  "primary_physician", True,
         "Calibration lead", ONE_MONTH_AGO, STARK_PROVIDER, ONE_MONTH_AGO),
        (CTM_20, CT_VISION_CALIB, BANNER_PROVIDER, "specialist", False,
         "Calibration support", ONE_MONTH_AGO, STARK_PROVIDER, ONE_MONTH_AGO),

        # Gamora cross-cultural trauma: Romanoff (lead) + Barton
        (CTM_21, CT_GAMORA, ROMANOFF_PROVIDER, "primary_physician", True,
         "Cross-cultural trauma lead", ONE_WEEK_AGO, ROMANOFF_PROVIDER, ONE_WEEK_AGO),
        (CTM_22, CT_GAMORA, BARTON_PROVIDER,   "support_clinician", False,
         "Cross-cultural support", ONE_WEEK_AGO, ROMANOFF_PROVIDER, ONE_WEEK_AGO),

        # T'Challa bereavement: Stark (lead) + Rogers + Banner
        (CTM_23, CT_TCHALLA, STARK_PROVIDER,  "primary_physician", True,
         "Bereavement counseling lead", FIVE_DAYS_AGO, STARK_PROVIDER, FIVE_DAYS_AGO),
        (CTM_24, CT_TCHALLA, ROGERS_PROVIDER, "consulting_specialist", False,
         "Counseling consult", FIVE_DAYS_AGO, STARK_PROVIDER, FIVE_DAYS_AGO),
        (CTM_25, CT_TCHALLA, BANNER_PROVIDER, "specialist", False,
         "Sleep + screening battery", FIVE_DAYS_AGO, STARK_PROVIDER, FIVE_DAYS_AGO),

        (CTM_26, CT_PARKER, ROMANOFF_PROVIDER, "therapist", False,
         "Trauma-focused therapy", THREE_WEEKS_AGO, ROGERS_PROVIDER, THREE_WEEKS_AGO),
        (CTM_27, CT_PARKER, STARK_PROVIDER,    "consulting_specialist", False,
         "Sleep-tracking wearables consult", TWO_WEEKS_AGO,   ROGERS_PROVIDER, TWO_WEEKS_AGO),

        (CTM_28, CT_MAXIMOFF, ROMANOFF_PROVIDER, "therapist", False,
         "Emotion-regulation support", TWO_WEEKS_AGO, BANNER_PROVIDER, TWO_WEEKS_AGO),

        (CTM_29, CT_BARNES_PTSD, BANNER_PROVIDER, "specialist", False,
         "Psychiatry input", ONE_MONTH_AGO, ROMANOFF_PROVIDER, ONE_MONTH_AGO),
        (CTM_30, CT_BARNES_PTSD, STARK_PROVIDER,  "consulting_specialist", False,
         "TMS / neuromodulation consult", THREE_WEEKS_AGO, ROMANOFF_PROVIDER, THREE_WEEKS_AGO),

        (CTM_31, CT_LANG, STARK_PROVIDER,    "consulting_specialist", False,
         "Telehealth platform consult", TWO_WEEKS_AGO, BARTON_PROVIDER, TWO_WEEKS_AGO),
        (CTM_32, CT_LANG, ROMANOFF_PROVIDER, "support_clinician", False,
         "Reintegration history interview", ONE_WEEK_AGO,  BARTON_PROVIDER, ONE_WEEK_AGO),

        (CTM_33, CT_WILSON, BANNER_PROVIDER, "specialist", False,
         "Psychiatry consult", ONE_WEEK_AGO, ROGERS_PROVIDER, ONE_WEEK_AGO),

        (CTM_34, CT_GAMORA, BANNER_PROVIDER, "specialist", False,
         "Cultural formulation consult", ONE_WEEK_AGO, ROMANOFF_PROVIDER, ONE_WEEK_AGO),
        (CTM_35, CT_GAMORA, STARK_PROVIDER,  "consulting_specialist", False,
         "Screening instrumentation consult", FIVE_DAYS_AGO, ROMANOFF_PROVIDER, FIVE_DAYS_AGO),
    ]
    await _tenant_upsert(session, "care_team_members", ctm_cols, members)

    # ── Care plan access policy (org-wide default — care_plan_id null) ──
    ap_cols = [
        "id", "care_plan_id", "access_model", "break_glass_enabled", "require_reason",
        "break_glass_duration_hours", "notify_patient", "allow_revoke", "created_at", "updated_at",
    ]
    await _tenant_upsert(session, "care_plan_access_policies", ap_cols, [
        (APOLICY, None, "org_wide", True, True, 4, True, True, ONE_MONTH_AGO, NOW),
    ])

    # ── Break-glass grants (2) ──
    bg_cols = ["id", "patient_id", "granted_to_id", "reason",
               "granted_at", "expires_at", "revoked_at", "revoked_by", "created_at"]
    await _tenant_upsert(session, "break_glass_grants", bg_cols, [
        (BG_FURY_BARNES, PAT_BARNES, FURY_PROVIDER,
         "Acute trauma de-escalation — clinical lead unavailable; needed prior trauma history for safety planning",
         TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=4), None, None, TWO_WEEKS_AGO),
        (BG_STARK_VISION, PAT_VISION, STARK_PROVIDER,
         "Urgent QA access — synthetic test patient (Vision); investigating screening-flow regression",
         ONE_WEEK_AGO, ONE_WEEK_AGO + timedelta(hours=4),
         FIVE_DAYS_AGO, FURY_PROVIDER, ONE_WEEK_AGO),
    ])

    # ── Break-glass access log (sessions tied to grants) ──
    bgal_cols = [
        "id", "grant_id", "requester_id", "session_start", "session_end", "ip_address",
        "user_agent", "resources_accessed", "access_count", "duration_seconds", "created_at",
    ]
    access_logs = [
        (ALOG_1, BG_FURY_BARNES, FURY_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=1),
         "10.0.0.1", "Mozilla/5.0 (break-glass-session)",
         json.dumps([{"type": "patient", "id": str(PAT_BARNES)}, {"type": "care_plan", "id": str(CP_BARNES_NEURO)}]),
         4, 3600, TWO_WEEKS_AGO),
        (ALOG_2, BG_FURY_BARNES, FURY_PROVIDER, TWO_WEEKS_AGO + timedelta(hours=2), TWO_WEEKS_AGO + timedelta(hours=2, minutes=20),
         "10.0.0.1", "Mozilla/5.0 (break-glass-followup)",
         json.dumps([{"type": "patient", "id": str(PAT_BARNES)}]), 2, 1200, TWO_WEEKS_AGO + timedelta(hours=2)),
        (ALOG_3, BG_STARK_VISION, STARK_PROVIDER, ONE_WEEK_AGO, ONE_WEEK_AGO + timedelta(minutes=45),
         "10.0.0.2", "Mozilla/5.0 (vision-urgent)",
         json.dumps([{"type": "patient", "id": str(PAT_VISION)}, {"type": "care_plan", "id": str(CP_VISION_DIAG)}]),
         6, 2700, ONE_WEEK_AGO),
        (ALOG_4, BG_STARK_VISION, STARK_PROVIDER, ONE_WEEK_AGO + timedelta(days=1), ONE_WEEK_AGO + timedelta(days=1, hours=1),
         "10.0.0.2", "Mozilla/5.0 (vision-return)",
         json.dumps([{"type": "care_plan", "id": str(CP_VISION_DIAG)}]), 3, 1800, ONE_WEEK_AGO + timedelta(days=1)),
        (ALOG_5, BG_FURY_BARNES, FURY_PROVIDER, TWO_WEEKS_AGO + timedelta(minutes=30), TWO_WEEKS_AGO + timedelta(minutes=50),
         "10.0.0.1", None,
         json.dumps([{"type": "episode", "id": str(EP_BARNES_NEURO)}]), 1, 1200, TWO_WEEKS_AGO + timedelta(minutes=30)),
        (ALOG_6, BG_FURY_BARNES, FURY_PROVIDER, TWO_WEEKS_AGO + timedelta(hours=3), TWO_WEEKS_AGO + timedelta(hours=3, minutes=15),
         "10.0.0.5", "curl/8.0",
         json.dumps([{"type": "patient", "id": str(PAT_BARNES)}]), 1, 900, TWO_WEEKS_AGO + timedelta(hours=3)),
        (ALOG_7, BG_STARK_VISION, STARK_PROVIDER, FIVE_DAYS_AGO + timedelta(hours=1), None,
         "10.0.0.2", "Mozilla/5.0",
         json.dumps([{"type": "patient", "id": str(PAT_VISION)}]), 2, None, FIVE_DAYS_AGO + timedelta(hours=1)),
        (ALOG_8, BG_FURY_BARNES, FURY_PROVIDER, TWO_WEEKS_AGO - timedelta(days=1), TWO_WEEKS_AGO - timedelta(days=1) + timedelta(minutes=30),
         "172.16.0.9", None, json.dumps([]), 0, 1800, TWO_WEEKS_AGO - timedelta(days=1)),
        (ALOG_9, BG_STARK_VISION, STARK_PROVIDER, ONE_WEEK_AGO + timedelta(hours=4), ONE_WEEK_AGO + timedelta(hours=4, minutes=10),
         "10.0.0.2", "Mozilla/5.0",
         json.dumps([{"type": "document", "id": str(DOC_VISION)}]), 2, 600, ONE_WEEK_AGO + timedelta(hours=4)),
        (ALOG_10, BG_FURY_BARNES, FURY_PROVIDER, TWO_WEEKS_AGO + timedelta(minutes=5), TWO_WEEKS_AGO + timedelta(minutes=25),
         "10.0.0.1", "Mozilla/5.0",
         json.dumps([{"type": "patient", "id": str(PAT_BARNES)}]), 5, 1200, TWO_WEEKS_AGO + timedelta(minutes=5)),
    ]
    await _tenant_upsert(session, "break_glass_access_log", bgal_cols, access_logs)

    # ── Documents (6) — care_plan_id (episode_id removed) ──
    doc_cols = ["id", "patient_id", "care_plan_id", "filename", "file_type",
                "storage_path", "document_hash", "document_type", "status",
                "document_source", "uploaded_by", "uploaded_at", "created_at", "updated_at"]
    documents = [
        (DOC_BARNES, PAT_BARNES, CP_BARNES_NEURO,
         "barnes_trauma_history_intake.pdf", "application/pdf",
         "/documents/tenant_avengers/barnes_trauma_history_intake.pdf",
         "sha256:abc123def456", "clinical_record", "uploaded", "upload",
         ROGERS_PROVIDER, ONE_MONTH_AGO, ONE_MONTH_AGO, NOW),
        (DOC_PARKER, PAT_PARKER, CP_PARKER_TRAUMA,
         "parker_pcl5_ptsd_screening.pdf", "application/pdf",
         "/documents/tenant_avengers/parker_pcl5_ptsd_screening.pdf",
         "sha256:def789ghi012", "lab_report", "uploaded", "upload",
         ROGERS_PROVIDER, THREE_WEEKS_AGO, THREE_WEEKS_AGO, NOW),
        (DOC_MAXIMOFF, PAT_MAXIMOFF, CP_MAXIMOFF_COG,
         "maximoff_polysomnography_summary.pdf", "application/pdf",
         "/documents/tenant_avengers/maximoff_polysomnography_summary.pdf",
         "sha256:jkl345mno678", "clinical_record", "uploaded", "upload",
         BANNER_PROVIDER, ONE_WEEK_AGO, ONE_WEEK_AGO, NOW),
        (DOC_VISION, PAT_VISION, CP_VISION_DIAG,
         "vision_synthetic_screening_run_log.pdf", "application/pdf",
         "/documents/tenant_avengers/vision_synthetic_screening_run_log.pdf",
         "sha256:pqr901stu234", "clinical_record", "pending", "upload",
         STARK_PROVIDER, ONE_WEEK_AGO, ONE_WEEK_AGO, NOW),
        (DOC_GAMORA, PAT_GAMORA, CP_GAMORA_TRAUMA,
         "gamora_cultural_formulation_summary.pdf", "application/pdf",
         "/documents/tenant_avengers/gamora_cultural_formulation_summary.pdf",
         "sha256:vwx567yza890", "clinical_record", "uploaded", "upload",
         ROMANOFF_PROVIDER, FIVE_DAYS_AGO, FIVE_DAYS_AGO, NOW),
        (DOC_TCHALLA, PAT_TCHALLA, CP_TCHALLA_ASSESS,
         "tchalla_grief_intake_summary.pdf", "application/pdf",
         "/documents/tenant_avengers/tchalla_grief_intake_summary.pdf",
         "sha256:bcd123efg456", "clinical_record", "uploaded", "upload",
         STARK_PROVIDER, FIVE_DAYS_AGO, FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "documents", doc_cols, documents)

    # ── Assessment result documents (6) ──
    assessment_docs = [
        (DOC_ASSESS_PARKER_PHQ9, PAT_PARKER, CP_PARKER_TRAUMA,
         "parker_phq9_results_scored.pdf", "application/pdf",
         "/documents/tenant_avengers/parker_phq9_results_scored.pdf",
         "sha256:phq9parker001", "lab_report", "uploaded", "system",
         ROGERS_PROVIDER, TWO_WEEKS_AGO + timedelta(hours=2), TWO_WEEKS_AGO + timedelta(hours=2), NOW),
        (DOC_ASSESS_PARKER_PCL5, PAT_PARKER, CP_PARKER_TRAUMA,
         "parker_pcl5_trauma_screening.pdf", "application/pdf",
         "/documents/tenant_avengers/parker_pcl5_trauma_screening.pdf",
         "sha256:pcl5parker002", "lab_report", "uploaded", "system",
         ROGERS_PROVIDER, THREE_WEEKS_AGO + timedelta(hours=3), THREE_WEEKS_AGO + timedelta(hours=3), NOW),
        (DOC_ASSESS_BARNES_MMSE, PAT_BARNES, CP_BARNES_NEURO,
         "barnes_pcl5_complex_ptsd_baseline.pdf", "application/pdf",
         "/documents/tenant_avengers/barnes_pcl5_complex_ptsd_baseline.pdf",
         "sha256:mmsbarnes003", "lab_report", "uploaded", "system",
         BANNER_PROVIDER, ONE_MONTH_AGO + timedelta(days=1, hours=2),
         ONE_MONTH_AGO + timedelta(days=1, hours=2), NOW),
        (DOC_ASSESS_MAXIMOFF_PHQ9, PAT_MAXIMOFF, CP_MAXIMOFF_MOOD,
         "maximoff_phq9_mood_assessment.pdf", "application/pdf",
         "/documents/tenant_avengers/maximoff_phq9_mood_assessment.pdf",
         "sha256:phq9maximoff04", "lab_report", "uploaded", "system",
         BANNER_PROVIDER, TWO_WEEKS_AGO + timedelta(hours=3),
         TWO_WEEKS_AGO + timedelta(hours=3), NOW),
        (DOC_ASSESS_VISION_COGN, PAT_VISION, CP_VISION_DIAG,
         "vision_synthetic_screening_battery_run.pdf", "application/pdf",
         "/documents/tenant_avengers/vision_synthetic_screening_battery_run.pdf",
         "sha256:cognvision005", "lab_report", "uploaded", "system",
         STARK_PROVIDER, ONE_WEEK_AGO + timedelta(days=1, hours=4),
         ONE_WEEK_AGO + timedelta(days=1, hours=4), NOW),
        (DOC_ASSESS_GAMORA_PHYSIO, PAT_GAMORA, CP_GAMORA_TRAUMA,
         "gamora_trauma_battery_partial.pdf", "application/pdf",
         "/documents/tenant_avengers/gamora_trauma_battery_partial.pdf",
         "sha256:physgamora006", "clinical_record", "pending", "system",
         ROMANOFF_PROVIDER, THREE_DAYS_AGO,
         THREE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "documents", doc_cols, assessment_docs)

    print("  -> Tenant schema (tenant_avengers) seeded.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def seed_clinical_model(session: AsyncSession) -> None:
    """Import the real clinical model Excel workbook via the assessment import pipeline.

    Picks the newest ``InsightCDS-Clinical-Model-v*.xlsx`` workbook on disk so
    the seed automatically tracks the latest mental-health DSM-5-TR model
    without requiring a manual seed update on each release.
    """
    from sqlalchemy import select

    from neoptio.modules.assessment.infrastructure.models import ClinicalModelVersionModel
    from neoptio.modules.assessment.application.excel_parser import parse_workbook
    from neoptio.modules.assessment.application.model_validator import validate_model
    from neoptio.modules.assessment.application.model_writer import persist_model

    platform_root = Path(__file__).resolve().parent.parent.parent
    candidates = sorted(
        platform_root.glob("InsightCDS-Clinical-Model-v*.xlsx"),
        key=lambda p: p.name,
    )
    if not candidates:
        print(
            f"  !! No InsightCDS-Clinical-Model-v*.xlsx workbook found at {platform_root} — "
            "skipping clinical model seed."
        )
        return

    excel_path = candidates[-1]
    # File names look like InsightCDS-Clinical-Model-v1.0.5.xlsx — extract the
    # version segment between the trailing -v and .xlsx so the DB row is
    # tagged with the workbook's actual version.
    version = excel_path.stem.rsplit("-v", 1)[-1]

    existing = await session.execute(
        select(ClinicalModelVersionModel.id).where(
            ClinicalModelVersionModel.model_id == "INSIGHT-CDS",
            ClinicalModelVersionModel.version == version,
        )
    )
    if existing.scalar_one_or_none() is not None:
        print(f"  -> Clinical model INSIGHT-CDS v{version} already exists, skipping.")
        return

    file_bytes = excel_path.read_bytes()
    parsed = parse_workbook(file_bytes)
    validation = validate_model(parsed)

    if not validation.is_valid:
        print(f"  !! Clinical model validation failed with {len(validation.errors)} errors — skipping.")
        for e in validation.errors[:5]:
            print(f"     [{e.stage}] {e.sheet} row {e.row}: {e.message}")
        return

    summary = await persist_model(session, parsed, validation, "INSIGHT-CDS", version)

    # Publish the model immediately for dev use
    from neoptio.modules.assessment.infrastructure.models import ClinicalModelVersionModel as MV

    result = await session.execute(select(MV).where(MV.id == summary.model_version_id))
    mv = result.scalar_one()
    mv.status = "published"
    mv.published_at = NOW

    print(
        f"  -> Clinical model seeded: INSIGHT-CDS v{version} (published)"
        f" — {summary.modules} modules, {summary.assessments} assessments,"
        f" {summary.questions} questions, {summary.algorithms} algorithms,"
        f" {summary.findings} findings"
    )


async def seed_screening_sessions(session: AsyncSession) -> None:
    """Create sample screening sessions for Avengers patients."""
    from sqlalchemy import select
    from neoptio.modules.assessment.infrastructure.models import (
        ClinicalModelVersionModel,
        ScreeningSessionModel,
    )

    await session.execute(text('SET search_path TO "tenant_avengers", shared'))

    # Get published model version
    mv_result = await session.execute(
        select(ClinicalModelVersionModel.id).where(
            ClinicalModelVersionModel.model_id == "INSIGHT-CDS",
            ClinicalModelVersionModel.status == "published",
        )
    )
    mv_id = mv_result.scalar_one_or_none()
    if mv_id is None:
        print("  !! No published clinical model — skipping screening seed.")
        return

    # Check if already seeded
    existing = await session.execute(
        select(ScreeningSessionModel.id).where(ScreeningSessionModel.id == SS_1)
    )
    if existing.scalar_one_or_none() is not None:
        print("  -> Screening sessions already exist, skipping.")
        return

    # Task entries for screening assignments
    tsk_cols = [
        "id", "episode_id", "task_type", "title", "description",
        "notes", "assessment_instance_id", "scheduled_at", "started_at",
        "status", "priority", "assigned_to", "due_at", "completed_at",
        "created_by", "created_at", "updated_at",
    ]
    screening_tasks = [
        # Parker: completed L1_UNIVERSAL screening
        (TSK_SS_1, EP_PARKER_TRAUMA, "assessment", "Assessment: L1_UNIVERSAL",
         "Level 1 universal screening for Peter Parker.",
         None, SS_1, None, TWO_WEEKS_AGO,
         "completed", "routine", ROGERS_PROVIDER, None, TWO_WEEKS_AGO + timedelta(hours=1),
         ROGERS_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=1)),
        # Barnes: in-progress INTRO
        (TSK_SS_2, EP_BARNES_PTSD, "assessment", "Assessment: INTRO",
         "Introduction and demographics for James Barnes.",
         None, SS_2, None, ONE_WEEK_AGO,
         "in-progress", "routine", ROMANOFF_PROVIDER, None, None,
         ROMANOFF_PROVIDER, ONE_WEEK_AGO, NOW),
        # Maximoff: assigned L1_UNIVERSAL (not started)
        (TSK_SS_3, EP_MAXIMOFF_COG, "assessment", "Assessment: L1_UNIVERSAL",
         "Level 1 universal screening for Wanda Maximoff.",
         None, SS_3, None, None,
         "requested", "routine", BANNER_PROVIDER, NOW + timedelta(days=7), None,
         BANNER_PROVIDER, NOW, NOW),
    ]
    await _tenant_upsert(session, "tasks", tsk_cols, screening_tasks)

    # Screening sessions
    ss_cols = [
        "id", "task_id", "model_version_id", "assessment_code", "token",
        "assigned_by", "parent_session_id", "status", "current_node_id",
        "answered_count", "total_count", "started_at", "completed_at",
        "deleted_at", "created_at", "updated_at",
    ]
    screening_sessions = [
        # Parker: completed
        (SS_1, TSK_SS_1, mv_id, "L1_UNIVERSAL", "seed-token-parker-l1-universal",
         ROGERS_PROVIDER, None, "completed", None,
         42, 42, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=1),
         None, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=1)),
        # Barnes: in_progress (interrupted)
        (SS_2, TSK_SS_2, mv_id, "INTRO", "seed-token-barnes-intro",
         ROMANOFF_PROVIDER, None, "interrupted", "L0_INTRO_Q001",
         3, 10, ONE_WEEK_AGO, None,
         None, ONE_WEEK_AGO, NOW),
        # Maximoff: assigned (not started)
        (SS_3, TSK_SS_3, mv_id, "L1_UNIVERSAL", "seed-token-maximoff-l1-universal",
         BANNER_PROVIDER, None, "assigned", None,
         0, 42, None, None,
         None, NOW, NOW),
    ]
    await _tenant_upsert(session, "screening_sessions", ss_cols, screening_sessions)

    # Sample responses for Parker's completed session — v1.1.0: integer score
    # replaces the legacy derived_value column.
    sr_cols = [
        "id", "session_id", "node_id", "fact_id", "fact_group",
        "data_type", "response_value", "score", "is_derived",
        "derived_source", "sequence", "responded_at", "created_at",
    ]
    sample_responses = [
        (_uid("00015001"), SS_1, "L1_UNIVERSAL_Q001", "L1_UNIVERSAL_Q001", None,
         "enumeration", "Yes", 1, False,
         None, 1, TWO_WEEKS_AGO, TWO_WEEKS_AGO),
        (_uid("00015002"), SS_1, "L1_UNIVERSAL_Q002", "L1_UNIVERSAL_Q002", None,
         "enumeration", "No", 0, False,
         None, 2, TWO_WEEKS_AGO, TWO_WEEKS_AGO),
        (_uid("00015003"), SS_1, "L1_UNIVERSAL_Q003", "L1_UNIVERSAL_Q003", None,
         "enumeration", "Yes", 1, False,
         None, 3, TWO_WEEKS_AGO, TWO_WEEKS_AGO),
    ]
    await _tenant_upsert(session, "screening_responses", sr_cols, sample_responses)

    # Sample result for Parker's completed session
    result_cols = [
        "id", "session_id", "evaluations", "findings_positive",
        "assessments_recommended", "report", "evaluated_at", "created_at",
    ]
    parker_report = {
        "session_id": str(SS_1),
        "assessment_code": "L1_UNIVERSAL",
        "completed_at": (TWO_WEEKS_AGO + timedelta(hours=1)).isoformat(),
        "responses": [
            {"node_id": "L1_UNIVERSAL_Q001", "response_value": "Yes"},
            {"node_id": "L1_UNIVERSAL_Q002", "response_value": "No"},
            {"node_id": "L1_UNIVERSAL_Q003", "response_value": "Yes"},
        ],
        "findings_positive": [],
        "assessments_recommended": ["L2_DD"],
    }
    screening_results = [
        (_uid("00016A01"), SS_1,
         json.dumps([{"algorithm_id": "ALG_L2_DD", "event": "ASSESSMENT", "result": True}]),
         [],
         ["L2_DD"],
         json.dumps(parker_report),
         TWO_WEEKS_AGO + timedelta(hours=1), TWO_WEEKS_AGO + timedelta(hours=1)),
    ]
    await _tenant_upsert(session, "screening_results", result_cols, screening_results)

    print("  -> Screening sessions seeded (3 sessions: 1 completed, 1 interrupted, 1 assigned).")


async def seed_report_templates(session: AsyncSession) -> None:
    """Seed governance report templates spanning the full lifecycle and most
    of the 23-block presentation catalog.

    Use cases covered (each row is a deliberately distinct demo):

    * ``DSM5TR_SCREENING_SUMMARY`` (system, approved + draft) — legacy CDS demo.
    * ``AUDIT_REPORT``             (system, approved)         — audit-flavoured report.
    * ``EVIDENCE_SUMMARY``         (system, pending_review)   — pending row in the queue.
    * ``clinical_report``          (system, approved)         — canonical default the
      resolver looks up by code; full 8-block layout.
    * ``clinical_report``          (Avengers org, approved)   — multi-tenant override of
      the same code with a different theme/header.
    * ``safety_brief``             (system, approved)         — short-form triage layout.
    * ``research_summary``         (system, approved)         — research/QA layout.
    * ``patient_facing_summary``   (Avengers org, draft)      — plain-language handout.
    """
    print("\n  [Governance] Seeding report templates...")

    # ── 1) Template rows (stable code+id; idempotent) ────────────────────
    tmpl_cols = ["id", "code", "name", "description", "active_version_id", "created_by", "created_at", "updated_at"]
    templates = [
        (TMPL_CLINICAL, "DSM5TR_SCREENING_SUMMARY", "Clinical Considerations (CDS)",
         "Production-ready clinical summary for DSM-5-TR screening assessments. CDS-safe language.",
         TMPLV_CLINICAL_10, FURY_ACCOUNT, ONE_MONTH_AGO, ONE_WEEK_AGO),
        (TMPL_AUDIT, "AUDIT_REPORT", "Audit Report",
         "Comprehensive audit report matching the simulator format with detailed behavioral summary and clinical patterns.",
         TMPLV_AUDIT_10, FURY_ACCOUNT, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        (TMPL_EVIDENCE, "EVIDENCE_SUMMARY", "Structured Evidence Report",
         "Evidence-based summary for clinical review. Currently in draft.",
         None, STARK_ACCOUNT, ONE_WEEK_AGO, ONE_WEEK_AGO),
        (TMPL_CLINICAL_REPORT, "clinical_report", "Clinical Report",
         "Canonical clinical report rendered for every assessment. Resolver default; "
         "orgs may override via scope='org' versions.",
         TMPLV_CLINICAL_REPORT_SYS, FURY_ACCOUNT, ONE_MONTH_AGO, ONE_WEEK_AGO),
        (TMPL_SAFETY_BRIEF, "safety_brief", "Safety Brief",
         "Short-form triage report — only subject, safety, and integrity. Designed "
         "for high-acuity workflows where reviewers need the minimum viable summary.",
         TMPLV_SAFETY_BRIEF_10, FURY_ACCOUNT, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        (TMPL_RESEARCH_SUMMARY, "research_summary", "Research Summary",
         "Research-flavoured layout — surfaces algorithm reasoning, research metrics, "
         "and queueing telemetry. Non-clinical use case (model evaluation).",
         TMPLV_RESEARCH_SUMMARY_10, BANNER_ACCOUNT, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        (TMPL_PATIENT_FACING, "patient_facing_summary", "Patient-Facing Summary",
         "Plain-language patient handout. Friendlier theme, A4 PDF profile. "
         "Currently in draft as the team finalises copy with the patient council.",
         None, ROGERS_ACCOUNT, ONE_WEEK_AGO, ONE_WEEK_AGO),
    ]
    await _upsert(session, "report_templates", tmpl_cols, templates)

    # ── 2) Template configs (the actual presentation contract) ───────────
    cfg_clinical_default = _template_config(
        enabled_blocks=[
            "subject", "clinical_impressions", "additional_pathways",
            "signals", "safety", "coverage", "integrity", "appendix_interview_log",
        ],
        block_config={
            "clinical_impressions": {
                "show_icd10": True,
                "show_narrative_quotes": True,
                "collapse_met_criteria_by_default": False,
            },
            "safety": {"hide_below_severity": "low"},
            "appendix_interview_log": {
                "hide_empty_narrative_rows": False,
                "collapse_by_default": True,
            },
        },
        primary_color="#0A3D62",
        accent_color="#1F8FFF",
        header_text="Neoptio — Clinical Assessment Report",
        footer_text="Confidential. For clinical use only.",
        disclaimer_html=(
            "<p><strong>Important:</strong> This report summarises evidence collected "
            "during an assessment. It is a clinical decision-support artefact and is "
            "not a diagnosis, treatment plan, or prescription.</p>"
        ),
    )

    cfg_clinical_avg_org = _template_config(
        enabled_blocks=[
            "subject", "clinical_impressions", "additional_pathways", "signals",
            "safety", "coverage", "integrity", "appendix_interview_log",
        ],
        block_config={
            "clinical_impressions": {"show_icd10": True, "show_narrative_quotes": True},
            "safety": {"hide_below_severity": "moderate"},
            "appendix_interview_log": {"collapse_by_default": True},
        },
        primary_color="#B71C1C",
        accent_color="#FFD54F",
        font_family="IBM Plex Sans",
        header_text="Stark Industries Clinical Assessment",
        footer_text="Avengers Initiative — confidential clinical summary.",
        disclaimer_html=(
            "<p><strong>Stark CDS notice:</strong> Generated by the Insight CDS engine. "
            "Decision support only — not a substitute for clinician judgement.</p>"
        ),
    )

    cfg_dsm5tr = _template_config(
        enabled_blocks=[
            "subject", "presenting_summary", "clinical_impressions",
            "clinician_themes", "safety", "integrity", "appendix_interview_log",
        ],
        block_config={
            "clinical_impressions": {"show_icd10": True, "show_narrative_quotes": True},
            "safety": {"hide_below_severity": "low"},
        },
        primary_color="#0F4DBC",
        header_text="DSM-5-TR Screening Summary",
        footer_text="Clinical decision support — not a diagnosis.",
    )

    cfg_audit = _template_config(
        enabled_blocks=[
            "subject", "presenting_summary", "clinical_impressions",
            "additional_pathways", "signals", "safety", "coverage",
            "fact_dictionary", "qa_checks", "integrity",
            "reasoning_trace", "appendix_interview_log", "about_report",
        ],
        block_config={
            "appendix_interview_log": {"collapse_by_default": False},
            "reasoning_trace": {"collapse_by_default": True},
        },
        primary_color="#1E3A5F",
        header_text="Neoptio Insight CDS Audit Report",
        footer_text="Audit-grade. Includes full reasoning trace.",
    )

    cfg_evidence = _template_config(
        enabled_blocks=[
            "subject", "clinical_impressions", "fact_dictionary",
            "spec_compliance", "completeness_check", "integrity", "about_report",
        ],
        primary_color="#5B21B6",
        header_text="Structured Evidence Report",
        footer_text="Evidence-grade summary — pending review.",
    )

    cfg_safety_brief = _template_config(
        enabled_blocks=["subject", "safety", "integrity"],
        block_config={"safety": {"hide_below_severity": "moderate"}},
        primary_color="#B91C1C",
        accent_color="#FCA5A5",
        header_text="Safety Brief — Triage",
        footer_text="Triage-grade. Use the full clinical report for treatment decisions.",
        disclaimer_html=(
            "<p><strong>Triage only.</strong> This brief shows safety signals at moderate "
            "severity and above. Always review the full report before acting.</p>"
        ),
        web_interactive=False,
        collapse_appendix_by_default=True,
        include_appendix=False,
    )

    cfg_research = _template_config(
        enabled_blocks=[
            "subject", "research_metrics", "reasoning_trace",
            "algorithm_queueing", "model_improvements", "about_report",
        ],
        block_config={
            "reasoning_trace": {"collapse_by_default": False},
            "algorithm_queueing": {"show_timing_buckets": True},
        },
        primary_color="#0F766E",
        accent_color="#5EEAD4",
        font_family="JetBrains Mono",
        header_text="Research Summary — Algorithm Evaluation",
        footer_text="Research artefact. Not for clinical use.",
        disclaimer_html=(
            "<p><strong>Research only.</strong> Generated for model evaluation. "
            "Do not use for clinical decision-making.</p>"
        ),
    )

    cfg_patient_facing = _template_config(
        enabled_blocks=[
            "disclaimer", "subject", "presenting_summary",
            "clinician_considerations", "about_report",
        ],
        block_config={
            "presenting_summary": {"plain_language": True},
        },
        primary_color="#2563EB",
        accent_color="#93C5FD",
        font_family="Inter",
        theme_mode="light",
        header_text="Your Visit Summary",
        footer_text="Questions? Talk to your care team.",
        disclaimer_html=(
            "<p>This is a summary of what we discussed today. It is written for you, "
            "not your insurance company. If anything looks wrong, please tell your clinician.</p>"
        ),
        page_size="A4",
        margin_mm=22,
        include_appendix=False,
        collapse_appendix_by_default=True,
    )

    # ── 3) Version rows (config_json refreshed on every re-run) ──────────
    ver_cols = [
        "id", "template_id", "version", "version_number",
        "template_type", "category", "content_type", "content_html", "theme_name",
        "sections_json", "bindings_json",
        "scope", "org_id", "config_json",
        "status",
        "submitted_at", "submitted_by", "reviewed_at", "reviewed_by", "review_notes",
        "retired_at", "retired_by", "created_by", "created_at", "updated_at",
    ]

    clinical_bindings = json.dumps(["patient", "patient_findings", "collateral_findings", "clinician_notes", "provenance", "report", "generated_at"])
    audit_bindings = json.dumps(["patient", "patient_findings", "collateral_findings", "assessment_instances", "clinician_notes", "provenance", "report", "generated_at"])

    versions = [
        # ── DSM5TR_SCREENING_SUMMARY v1.0.0 — system/approved (active) ──
        (TMPLV_CLINICAL_10, TMPL_CLINICAL, "1.0.0", 1,
         "clinical_summary", "mental_health", "jinja2", None, "default",
         None, clinical_bindings,
         "system", None, cfg_dsm5tr,
         "approved",
         ONE_MONTH_AGO, FURY_ACCOUNT, ONE_MONTH_AGO, STARK_ACCOUNT,
         "Gold standard CDS template — approved for production use",
         None, None, FURY_ACCOUNT, ONE_MONTH_AGO, ONE_MONTH_AGO),
        # ── DSM5TR_SCREENING_SUMMARY v1.1.0 — system/draft ──
        (TMPLV_CLINICAL_11, TMPL_CLINICAL, "1.1.0", 2,
         "clinical_summary", "mental_health", "jinja2", None, "fresh-teal",
         None, clinical_bindings,
         "system", None, cfg_dsm5tr,
         "draft",
         None, None, None, None, None,
         None, None, ROGERS_ACCOUNT, ONE_WEEK_AGO, ONE_WEEK_AGO),
        # ── AUDIT_REPORT v1.0.0 — system/approved ──
        (TMPLV_AUDIT_10, TMPL_AUDIT, "1.0.0", 1,
         "clinical_summary", "mental_health", "jinja2", None, "default",
         None, audit_bindings,
         "system", None, cfg_audit,
         "approved",
         THREE_WEEKS_AGO, FURY_ACCOUNT, TWO_WEEKS_AGO, STARK_ACCOUNT,
         "Audit report template — approved",
         None, None, FURY_ACCOUNT, THREE_WEEKS_AGO, TWO_WEEKS_AGO),
        # ── EVIDENCE_SUMMARY v1.0.0 — system/pending_review ──
        (TMPLV_EVIDENCE_10, TMPL_EVIDENCE, "1.0.0", 1,
         "evidence_report", "mental_health", "jinja2", None, "default",
         None, None,
         "system", None, cfg_evidence,
         "pending_review",
         ONE_WEEK_AGO, STARK_ACCOUNT, None, None, None,
         None, None, STARK_ACCOUNT, ONE_WEEK_AGO, ONE_WEEK_AGO),
        # ── clinical_report v1.0.0 — system/approved (the canonical default) ──
        (TMPLV_CLINICAL_REPORT_SYS, TMPL_CLINICAL_REPORT, "1.0.0", 1,
         "clinical_report", "mental_health", "jinja2", None, "default",
         None, clinical_bindings,
         "system", None, cfg_clinical_default,
         "approved",
         ONE_MONTH_AGO, FURY_ACCOUNT, ONE_MONTH_AGO, STARK_ACCOUNT,
         "Platform default clinical report — approved.",
         None, None, FURY_ACCOUNT, ONE_MONTH_AGO, ONE_WEEK_AGO),
        # ── clinical_report v1.0.0 — Avengers org override / approved ──
        (TMPLV_CLINICAL_REPORT_AVG, TMPL_CLINICAL_REPORT, "1.0.0-avengers", 2,
         "clinical_report", "mental_health", "jinja2", None, "default",
         None, clinical_bindings,
         "org", ORG_ID, cfg_clinical_avg_org,
         "approved",
         TWO_WEEKS_AGO, STARK_ACCOUNT, ONE_WEEK_AGO, FURY_ACCOUNT,
         "Avengers org override — Stark-branded clinical report.",
         None, None, STARK_ACCOUNT, TWO_WEEKS_AGO, ONE_WEEK_AGO),
        # ── safety_brief v1.0.0 — system/approved ──
        (TMPLV_SAFETY_BRIEF_10, TMPL_SAFETY_BRIEF, "1.0.0", 1,
         "safety_brief", "triage", "jinja2", None, "default",
         None, None,
         "system", None, cfg_safety_brief,
         "approved",
         TWO_WEEKS_AGO, FURY_ACCOUNT, TWO_WEEKS_AGO, STARK_ACCOUNT,
         "Triage-only short-form report — approved.",
         None, None, FURY_ACCOUNT, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        # ── research_summary v1.0.0 — system/approved ──
        (TMPLV_RESEARCH_SUMMARY_10, TMPL_RESEARCH_SUMMARY, "1.0.0", 1,
         "research_summary", "research", "jinja2", None, "default",
         None, None,
         "system", None, cfg_research,
         "approved",
         THREE_WEEKS_AGO, BANNER_ACCOUNT, TWO_WEEKS_AGO, FURY_ACCOUNT,
         "Banner-led research evaluation template.",
         None, None, BANNER_ACCOUNT, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        # ── patient_facing_summary v0.9.0 — Avengers org / draft ──
        (TMPLV_PATIENT_FACING_09, TMPL_PATIENT_FACING, "0.9.0", 1,
         "patient_facing", "communication", "jinja2", None, "default",
         None, None,
         "org", ORG_ID, cfg_patient_facing,
         "draft",
         None, None, None, None, None,
         None, None, ROGERS_ACCOUNT, ONE_WEEK_AGO, ONE_WEEK_AGO),
    ]
    await _upsert_template_versions(session, ver_cols, versions)

    print(
        "  -> Report templates seeded "
        "(7 templates, 9 versions: 6 approved [1 system clinical_report + 1 Avengers override + 4 system specialty], "
        "2 draft, 1 pending)."
    )


async def main() -> None:
    print("==> Avengers seed — populating dev database")
    print(f"    DB: {settings.database_url.split('@')[1] if '@' in settings.database_url else settings.database_url}")

    engine = create_async_engine(settings.database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        async with session.begin():
            await seed_shared(session)
            await seed_report_templates(session)
            await seed_tenant(session)
            await seed_clinical_model(session)
            await seed_screening_sessions(session)

    await engine.dispose()
    print("==> Avengers seed complete.")


if __name__ == "__main__":
    asyncio.run(main())
