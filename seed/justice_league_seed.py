"""
Justice League seed — populates shared + tenant tables with DC Universe dev data.

Usage:
    cd neoptio-platform && python database/seed/justice_league_seed.py

Password for all accounts: JusticeLeague@2026!
Organisation:              Justice League (slug: justice-league)
Idempotent:                skips rows that already exist.

Can run alongside avengers_seed.py — uses non-overlapping UUIDs (d0 prefix).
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
# Deterministic UUIDs  (d0000000-0000-4000-a000-0000XXXXXXXX)
# ---------------------------------------------------------------------------

def _uid(suffix: str) -> uuid.UUID:
    return uuid.UUID(f"d0000000-0000-4000-a000-0000{suffix}")

# ── Organization ──
ORG_ID = _uid("00000100")

# ── Accounts ──
WAYNE_ACCOUNT    = _uid("00001001")
KENT_ACCOUNT     = _uid("00001002")
PRINCE_ACCOUNT   = _uid("00001003")
ALLEN_ACCOUNT    = _uid("00001004")
CURRY_ACCOUNT    = _uid("00001005")
STONE_ACCOUNT    = _uid("00001006")
ALFRED_ACCOUNT   = _uid("00001007")

# ── Providers ──
WAYNE_PROVIDER   = _uid("00002001")
KENT_PROVIDER    = _uid("00002002")
PRINCE_PROVIDER  = _uid("00002003")
ALLEN_PROVIDER   = _uid("00002004")
CURRY_PROVIDER   = _uid("00002005")
STONE_PROVIDER   = _uid("00002006")
ALFRED_PROVIDER  = _uid("00002007")

# ── Memberships ──
WAYNE_MEMBERSHIP   = _uid("00003001")
KENT_MEMBERSHIP    = _uid("00003002")
PRINCE_MEMBERSHIP  = _uid("00003003")
ALLEN_MEMBERSHIP   = _uid("00003004")
CURRY_MEMBERSHIP   = _uid("00003005")
STONE_MEMBERSHIP   = _uid("00003006")
ALFRED_MEMBERSHIP  = _uid("00003007")

# ── Roles ──
ROLE_ADMIN    = _uid("00004001")
ROLE_PROVIDER = _uid("00004002")
ROLE_VIEWER   = _uid("00004003")

# ── Role assignments ──
RA_WAYNE   = _uid("00005001")
RA_KENT    = _uid("00005002")
RA_PRINCE  = _uid("00005003")
RA_ALLEN   = _uid("00005004")
RA_CURRY   = _uid("00005005")
RA_STONE   = _uid("00005006")
RA_ALFRED  = _uid("00005007")

# ── Identifier types ──
IDTYPE_NPI   = _uid("00006001")
IDTYPE_BADGE = _uid("00006002")

# ── Provider identifiers ──
PIDID_KENT    = _uid("00007001")
PIDID_PRINCE  = _uid("00007002")
PIDID_ALLEN   = _uid("00007003")
PIDID_WAYNE   = _uid("00007004")
PIDID_STONE   = _uid("00007005")

# ── Cross-org: Tony Stark (Avengers) as provider in Justice League ──
def _avg_uid(suffix: str) -> uuid.UUID:
    return uuid.UUID(f"a0000000-0000-4000-a000-0000{suffix}")

STARK_ACCOUNT    = _avg_uid("00001002")  # created by Avengers seed
STARK_PROVIDER   = _avg_uid("00002002")  # created by Avengers seed
STARK_JL_MEMBERSHIP = _uid("00003008")
RA_STARK_JL         = _uid("00005008")

# ── Invitations ──
INV_GORDON   = _uid("0001C001")
INV_JORDAN   = _uid("0001C002")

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

# ── Patients (tenant-scoped) ──
PAT_QUINN    = _uid("00010001")
PAT_KYLE     = _uid("00010002")
PAT_DENT     = _uid("00010003")
PAT_ISLEY    = _uid("00010004")
PAT_NYGMA    = _uid("00010005")
PAT_COBBLEPOT = _uid("00010006")

# ── Patient identifiers ──
PATID_QUINN     = _uid("0001B001")
PATID_KYLE      = _uid("0001B002")
PATID_DENT      = _uid("0001B003")
PATID_ISLEY     = _uid("0001B004")
PATID_NYGMA     = _uid("0001B005")
PATID_COBBLEPOT = _uid("0001B006")

# ── Care plans (one per episode; inserted before episodes) ──
CP_QUINN_PSYCH    = _uid("00010501")
CP_QUINN_REHAB    = _uid("00010502")
CP_KYLE_TRAUMA    = _uid("00010503")
CP_DENT_BURN      = _uid("00010504")
CP_DENT_PSYCH     = _uid("00010505")
CP_ISLEY_TOX      = _uid("00010506")
CP_NYGMA_COMP     = _uid("00010507")
CP_COBBLEPOT_RESP = _uid("00010508")

# ── Episodes ──
EP_QUINN_PSYCH    = _uid("00011001")
EP_QUINN_REHAB    = _uid("00011002")
EP_KYLE_TRAUMA    = _uid("00011003")
EP_DENT_BURN      = _uid("00011004")
EP_DENT_PSYCH     = _uid("00011005")
EP_ISLEY_TOX      = _uid("00011006")
EP_NYGMA_COMP     = _uid("00011007")
EP_COBBLEPOT_RESP = _uid("00011008")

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

# ── Care teams ──
CT_QUINN_PSYCH  = _uid("00014001")
CT_KYLE_TRAUMA  = _uid("00014002")
CT_DENT_BURN    = _uid("00014003")
CT_DENT_PSYCH   = _uid("00014004")
CT_ISLEY_TOX    = _uid("00014005")
CT_NYGMA_COMP   = _uid("00014006")
CT_COBBLEPOT    = _uid("00014007")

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

# ── Access policy ──
APOLICY = _uid("00016001")

# ── Break-glass grants ──
BG_WAYNE_DENT = _uid("00017001")

# ── Access log ──
ALOG_1 = _uid("00018001")
ALOG_2 = _uid("00018002")
ALOG_3 = _uid("00018003")
ALOG_4 = _uid("00018004")
ALOG_5 = _uid("00018005")
ALOG_6 = _uid("00018006")

# ── Documents ──
DOC_QUINN = _uid("00019001")
DOC_DENT  = _uid("00019002")
DOC_ISLEY = _uid("00019003")

# ── Report Templates (governance) ──
# Justice-League-only templates (codes globally unique):
TMPL_FORENSIC          = _uid("00020001")
TMPLV_FORENSIC_10      = _uid("00021001")  # retired (superseded by 2.0.0)
TMPLV_FORENSIC_20      = _uid("00021002")  # approved (active)
TMPL_PEER_REVIEW       = _uid("00020002")
TMPLV_PEER_REVIEW_10   = _uid("00021003")  # pending_review
# Cross-seed reference: the JL org override for `clinical_report` lives on
# the Avengers-owned template row (TMPL_CLINICAL_REPORT in avengers_seed.py).
AVG_TMPL_CLINICAL_REPORT  = _avg_uid("00020010")
TMPLV_JL_CLINICAL_REPORT  = _uid("00021010")  # JL-org override, approved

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
# Permissions
# ---------------------------------------------------------------------------

ALL_PERMISSIONS = [
    "view_patients", "edit_patients", "create_patients", "delete_patients",
    "manage_providers", "manage_roles", "manage_org", "view_audit_log",
    "manage_templates", "manage_assessments",
    "manage_care_teams", "manage_access_policies", "view_break_glass_log",
    "revoke_break_glass", "upload_documents", "manage_care_plans",
    "manage_episodes", "manage_tasks",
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

    Re-running the seed resets the content for stable seed UUIDs — important
    when we change strings (care-plan titles, audit-log details, etc.) across
    releases.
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
            if isinstance(v, dict):
                params[k] = json.dumps(v)
        await session.execute(sql, params)


async def _tenant_upsert(session: AsyncSession, table: str, columns: list[str], rows: list[tuple]) -> None:
    """Tenant-schema variant of :func:`_upsert` with refresh-on-conflict semantics."""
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
            if isinstance(v, dict):
                params[k] = json.dumps(v)
        await session.execute(sql, params)


async def _upsert_template_versions(
    session: AsyncSession, columns: list[str], rows: list[tuple]
) -> None:
    """Upsert into ``shared.report_template_versions`` refreshing the v1
    presentation contract on every run. See the matching helper in
    ``avengers_seed.py`` for rationale.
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
            if isinstance(v, dict):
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
    """Build a TemplateConfig-shaped dict (mirrors the Avengers helper)."""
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
    pw_hash = hash_password("JusticeLeague@2026!")
    avg_pw_hash = hash_password("Avengers@2026!")

    # ── Organization ──
    await _upsert(session, "organizations",
        ["id", "name", "slug", "tier", "status", "is_test_org", "settings", "created_at", "updated_at"],
        [(ORG_ID, "Justice League", "justice-league", "enterprise", "active", True,
          '{"timezone": "America/Chicago"}', NOW, NOW)])

    # ── Accounts (7) ──
    acct_cols = ["id", "email", "password_hash", "auth_provider", "status",
                 "is_platform_admin", "failed_login_count", "token_version",
                 "last_login_at", "created_at", "updated_at"]
    accounts = [
        (WAYNE_ACCOUNT,  "bruce.wayne@justiceleague.dev",   pw_hash, "local", "active", True,  0, 0, THREE_DAYS_AGO,  SIX_WEEKS_AGO,   NOW),
        (KENT_ACCOUNT,   "clark.kent@justiceleague.dev",    pw_hash, "local", "active", False, 0, 0, FIVE_DAYS_AGO,   ONE_MONTH_AGO,   NOW),
        (PRINCE_ACCOUNT, "diana.prince@justiceleague.dev",  pw_hash, "local", "active", False, 0, 0, ONE_WEEK_AGO,    ONE_MONTH_AGO,   NOW),
        (ALLEN_ACCOUNT,  "barry.allen@justiceleague.dev",   pw_hash, "local", "active", False, 0, 0, TWO_WEEKS_AGO,   ONE_MONTH_AGO,   NOW),
        (CURRY_ACCOUNT,  "arthur.curry@justiceleague.dev",  pw_hash, "local", "active", False, 0, 0, ONE_WEEK_AGO,    THREE_WEEKS_AGO, NOW),
        (STONE_ACCOUNT,  "victor.stone@justiceleague.dev",  pw_hash, "local", "active", False, 0, 0, THREE_DAYS_AGO,  THREE_WEEKS_AGO, NOW),
        (ALFRED_ACCOUNT, "alfred.pennyworth@justiceleague.dev", pw_hash, "local", "active", False, 0, 0, None,         THREE_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "accounts", acct_cols, accounts)

    # ── Providers (7) ──
    prov_cols = ["id", "account_id", "first_name", "last_name", "display_name", "phone", "created_at", "updated_at"]
    providers = [
        (WAYNE_PROVIDER,  WAYNE_ACCOUNT,  "Bruce",  "Wayne",      "Dr. Bruce Wayne",      "+1-212-555-1001", SIX_WEEKS_AGO,   NOW),
        (KENT_PROVIDER,   KENT_ACCOUNT,   "Clark",  "Kent",       "Dr. Clark Kent",       "+1-316-555-1002", ONE_MONTH_AGO,   NOW),
        (PRINCE_PROVIDER, PRINCE_ACCOUNT, "Diana",  "Prince",     "Dr. Diana Prince",     "+1-202-555-1003", ONE_MONTH_AGO,   NOW),
        (ALLEN_PROVIDER,  ALLEN_ACCOUNT,  "Barry",  "Allen",      "Dr. Barry Allen",      "+1-816-555-1004", ONE_MONTH_AGO,   NOW),
        (CURRY_PROVIDER,  CURRY_ACCOUNT,  "Arthur", "Curry",      "Dr. Arthur Curry",     "+1-207-555-1005", THREE_WEEKS_AGO, NOW),
        (STONE_PROVIDER,  STONE_ACCOUNT,  "Victor", "Stone",      "Dr. Victor Stone",     "+1-313-555-1006", THREE_WEEKS_AGO, NOW),
        (ALFRED_PROVIDER, ALFRED_ACCOUNT, "Alfred", "Pennyworth", "Alfred Pennyworth",    "+1-212-555-1007", THREE_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "providers", prov_cols, providers)

    # ── Cross-org stubs: ensure Tony Stark (Avengers) exists for membership FK ──
    await _upsert(session, "accounts", acct_cols, [
        (STARK_ACCOUNT, "tony.stark@avengers.dev", avg_pw_hash, "local", "active", False, 0, 0, FIVE_DAYS_AGO, ONE_MONTH_AGO, NOW),
    ])
    await _upsert(session, "providers", prov_cols, [
        (STARK_PROVIDER, STARK_ACCOUNT, "Tony", "Stark", "Dr. Tony Stark", "+1-212-555-0002", ONE_MONTH_AGO, NOW),
    ])

    # ── Roles (3) — must be inserted before org_member_roles ──
    role_cols = ["id", "org_id", "name", "description", "permissions", "is_system_role", "created_at", "updated_at"]
    roles = [
        (ROLE_ADMIN,    ORG_ID, "org_admin", "Full administrative access",           json.dumps(ALL_PERMISSIONS),      True, SIX_WEEKS_AGO, NOW),
        (ROLE_PROVIDER, ORG_ID, "provider",  "Clinical provider with patient access", json.dumps(PROVIDER_PERMISSIONS), True, SIX_WEEKS_AGO, NOW),
        (ROLE_VIEWER,   ORG_ID, "viewer",    "Read-only access",                     json.dumps(VIEWER_PERMISSIONS),   True, SIX_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "roles", role_cols, roles)

    # ── Org member roles (membership + role in one row) ──
    mr_cols = ["id", "provider_id", "org_id", "role_id", "assigned_by", "status", "joined_at", "created_at"]
    member_roles = [
        (WAYNE_MEMBERSHIP,    WAYNE_PROVIDER,   ORG_ID, ROLE_ADMIN,    WAYNE_PROVIDER,  "active", SIX_WEEKS_AGO,   SIX_WEEKS_AGO),
        (KENT_MEMBERSHIP,     KENT_PROVIDER,    ORG_ID, ROLE_PROVIDER, WAYNE_PROVIDER,  "active", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (PRINCE_MEMBERSHIP,   PRINCE_PROVIDER,  ORG_ID, ROLE_PROVIDER, WAYNE_PROVIDER,  "active", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (ALLEN_MEMBERSHIP,    ALLEN_PROVIDER,   ORG_ID, ROLE_PROVIDER, WAYNE_PROVIDER,  "active", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (CURRY_MEMBERSHIP,    CURRY_PROVIDER,   ORG_ID, ROLE_PROVIDER, WAYNE_PROVIDER,  "active", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (STONE_MEMBERSHIP,    STONE_PROVIDER,   ORG_ID, ROLE_PROVIDER, WAYNE_PROVIDER,  "active", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (ALFRED_MEMBERSHIP,   ALFRED_PROVIDER,  ORG_ID, ROLE_VIEWER,   WAYNE_PROVIDER,  "active", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (STARK_JL_MEMBERSHIP, STARK_PROVIDER,   ORG_ID, ROLE_PROVIDER, WAYNE_PROVIDER,  "active", ONE_WEEK_AGO,    ONE_WEEK_AGO),
    ]
    await _upsert(session, "org_member_roles", mr_cols, member_roles)

    # ── Identifier types (2) ──
    it_cols = ["id", "org_id", "name", "is_required", "scope", "description", "applies_to", "created_at"]
    id_types = [
        (IDTYPE_NPI,   ORG_ID, "National Provider Identifier", True,  "org", "10-digit CMS National Provider Identifier", "provider", SIX_WEEKS_AGO),
        (IDTYPE_BADGE, ORG_ID, "Watchtower Access Code",       False, "org", "Watchtower facility access badge code",      "both",     SIX_WEEKS_AGO),
    ]
    await _upsert(session, "identifier_types", it_cols, id_types)

    # ── Provider identifiers (5) ──
    pi_cols = ["id", "member_role_id", "identifier_type_id", "value", "created_at", "updated_at"]
    prov_ids = [
        (PIDID_KENT,   KENT_MEMBERSHIP,   IDTYPE_NPI,   "5556667770", ONE_MONTH_AGO,   NOW),
        (PIDID_PRINCE, PRINCE_MEMBERSHIP, IDTYPE_NPI,   "5556667771", ONE_MONTH_AGO,   NOW),
        (PIDID_ALLEN,  ALLEN_MEMBERSHIP,  IDTYPE_NPI,   "5556667772", ONE_MONTH_AGO,   NOW),
        (PIDID_WAYNE,  WAYNE_MEMBERSHIP,  IDTYPE_NPI,   "5556667773", SIX_WEEKS_AGO,   NOW),
        (PIDID_STONE,  STONE_MEMBERSHIP,  IDTYPE_BADGE, "WT-ACCESS-042", THREE_WEEKS_AGO, NOW),
    ]
    await _upsert(session, "provider_identifiers", pi_cols, prov_ids)

    # ── Invitations (2) ──
    inv_cols = ["id", "org_id", "email", "invited_by", "role_id", "status",
                "token_hash", "expires_at", "accepted_at", "created_at"]
    invitations = [
        (INV_GORDON, ORG_ID, "jim.gordon@justiceleague.dev", WAYNE_PROVIDER, ROLE_VIEWER,
         "pending", "sha256_fake_token_gordon_001", NOW + timedelta(days=7), None, THREE_DAYS_AGO),
        (INV_JORDAN, ORG_ID, "hal.jordan@justiceleague.dev", WAYNE_PROVIDER, ROLE_PROVIDER,
         "expired", "sha256_fake_token_jordan_002", TWO_WEEKS_AGO, None, ONE_MONTH_AGO),
    ]
    await _upsert(session, "invitations", inv_cols, invitations)

    # ── Platform audit log ──
    pal_cols = ["id", "account_id", "org_id", "event_type", "detail", "ip_address", "created_at"]
    platform_audits = [
        (AUDIT_1, WAYNE_ACCOUNT, ORG_ID, "account_registered",
         json.dumps({"email": "bruce.wayne@justiceleague.dev"}), "172.16.0.1", SIX_WEEKS_AGO),
        (AUDIT_2, KENT_ACCOUNT, ORG_ID, "account_registered",
         json.dumps({"email": "clark.kent@justiceleague.dev"}), "172.16.0.2", ONE_MONTH_AGO),
        (AUDIT_3, PRINCE_ACCOUNT, ORG_ID, "account_registered",
         json.dumps({"email": "diana.prince@justiceleague.dev"}), "172.16.0.3", ONE_MONTH_AGO),
        (AUDIT_4, WAYNE_ACCOUNT, ORG_ID, "login_success",
         json.dumps({"method": "password"}), "172.16.0.1", THREE_DAYS_AGO),
        (AUDIT_5, KENT_ACCOUNT, ORG_ID, "login_success",
         json.dumps({"method": "password"}), "172.16.0.2", FIVE_DAYS_AGO),
    ]
    await _upsert(session, "platform_audit_log", pal_cols, platform_audits)

    print("  -> Shared schema seeded (Justice League).")


async def seed_tenant(session: AsyncSession) -> None:
    await create_tenant_schema(session, "justice-league")
    await session.flush()

    conn = await session.connection()
    await conn.execute(text('SET search_path TO "tenant_justice-league", shared'))

    # ── Tenant audit log ──
    tal_cols = [
        "id", "account_id", "event_type", "detail", "ip_address",
        "care_plan_id", "patient_visible", "created_at",
    ]
    tenant_audits = [
        (AUDIT_6, WAYNE_ACCOUNT, "org_created",
         json.dumps({"org_name": "Justice League — Behavioral Health Network"}), "172.16.0.1", None, False, SIX_WEEKS_AGO),
        (AUDIT_7, WAYNE_ACCOUNT, "break_glass.granted",
         json.dumps({"patient": "Harvey Dent", "reason": "Emergency psychiatric evaluation — acute dissociative episode"}),
         "172.16.0.1", CP_DENT_PSYCH, False, TWO_WEEKS_AGO),
        (AUDIT_8, KENT_ACCOUNT, "patient.created",
         json.dumps({"patient": "Harleen Quinzel"}), "172.16.0.2", None, False, THREE_WEEKS_AGO),
        (AUDIT_9, PRINCE_ACCOUNT, "patient.created",
         json.dumps({"patient": "Selina Kyle"}), "172.16.0.3", None, False, THREE_WEEKS_AGO),
        (AUDIT_10, WAYNE_ACCOUNT, "invitation_sent",
         json.dumps({"email": "jim.gordon@justiceleague.dev", "role": "viewer"}), "172.16.0.1", None, False, THREE_DAYS_AGO),
        (AUDIT_11, KENT_ACCOUNT, "episode.created",
         json.dumps({"patient": "Harleen Quinzel", "title": "Complex PTSD Rehabilitation Program"}),
         "172.16.0.2", CP_QUINN_PSYCH, False, THREE_WEEKS_AGO),
        (AUDIT_12, ALLEN_ACCOUNT, "care_team.member_added",
         json.dumps({"team": "Dent MDD & Trauma Care Team", "member": "Barry Allen"}),
         "172.16.0.4", CP_DENT_BURN, False, TWO_WEEKS_AGO),
    ]
    await _tenant_upsert(session, "audit_log", tal_cols, tenant_audits)

    # ── Patients (6) ──
    pat_cols = [
        "id", "account_id", "first_name", "last_name", "middle_name",
        "date_of_birth", "sex", "gender_identity", "email", "phone",
        "language_preference", "status", "is_deceased", "registration_status",
        "data_classification", "created_by", "created_at", "updated_at",
    ]
    patients = [
        (PAT_QUINN, None, "Harleen", "Quinzel", "Frances",
         date(1990, 7, 20), "female", "female", "harley.quinn@mail.example", "+1-718-555-2001",
         "en", "active", False, "registered", "production", KENT_PROVIDER,
         THREE_WEEKS_AGO, NOW),
        (PAT_KYLE, None, "Selina", "Kyle", None,
         date(1988, 3, 14), "female", "female", "selina.kyle@mail.example", "+1-212-555-2002",
         "en", "active", False, "registered", "production", PRINCE_PROVIDER,
         THREE_WEEKS_AGO, NOW),
        (PAT_DENT, None, "Harvey", "Dent", None,
         date(1975, 10, 12), "male", "male", "harvey.dent@mail.example", "+1-212-555-2003",
         "en", "active", False, "registered", "production", WAYNE_PROVIDER,
         ONE_MONTH_AGO, NOW),
        (PAT_ISLEY, None, "Pamela", "Isley", "Lillian",
         date(1985, 6, 1), "female", "female", "pamela.isley@mail.example", "+1-347-555-2004",
         "en", "active", False, "registered", "production", ALLEN_PROVIDER,
         TWO_WEEKS_AGO, NOW),
        (PAT_NYGMA, None, "Edward", "Nygma", None,
         date(1982, 11, 9), "male", "male", "edward.nygma@mail.example", "+1-646-555-2005",
         "en", "active", False, "registered", "production", STONE_PROVIDER,
         ONE_WEEK_AGO, NOW),
        (PAT_COBBLEPOT, None, "Oswald", "Cobblepot", "Chesterfield",
         date(1970, 2, 28), "male", "male", "oswald.cobblepot@mail.example", "+1-917-555-2006",
         "en", "active", False, "registered", "production", CURRY_PROVIDER,
         FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "patients", pat_cols, patients)

    # ── Patient identifiers ──
    patid_cols = ["id", "patient_id", "identifier_type_id", "value", "created_at", "updated_at"]
    pat_ids = [
        (PATID_QUINN,     PAT_QUINN,     IDTYPE_BADGE, "JL-MRN-001", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (PATID_KYLE,      PAT_KYLE,      IDTYPE_BADGE, "JL-MRN-002", THREE_WEEKS_AGO, THREE_WEEKS_AGO),
        (PATID_DENT,      PAT_DENT,      IDTYPE_BADGE, "JL-MRN-003", ONE_MONTH_AGO,   ONE_MONTH_AGO),
        (PATID_ISLEY,     PAT_ISLEY,     IDTYPE_BADGE, "JL-MRN-004", TWO_WEEKS_AGO,   TWO_WEEKS_AGO),
        (PATID_NYGMA,     PAT_NYGMA,     IDTYPE_BADGE, "JL-MRN-005", ONE_WEEK_AGO,    ONE_WEEK_AGO),
        (PATID_COBBLEPOT, PAT_COBBLEPOT, IDTYPE_BADGE, "JL-MRN-006", FIVE_DAYS_AGO,   FIVE_DAYS_AGO),
    ]
    await _tenant_upsert(session, "patient_identifiers", patid_cols, pat_ids)

    # ── Care plans (8) ──
    cp_cols = [
        "id", "patient_id", "title", "description", "primary_condition", "severity", "vignette", "status",
        "period_start", "period_end", "medical_history", "presenting_complaint", "risk_factors",
        "treatment_goals", "medications", "allergies", "notes", "created_by", "deleted_at",
        "created_at", "updated_at",
    ]
    _nj = None
    care_plans = [
        (CP_QUINN_PSYCH, PAT_QUINN, "Complex PTSD Rehabilitation Program",
         {"text": "Complex PTSD with dissociative features following prolonged exposure to psychological manipulation and coercion."},
         "Complex PTSD", "severe", False, "active", THREE_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         KENT_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (CP_QUINN_REHAB, PAT_QUINN, "Cognitive Behavioral Therapy Program",
         {"text": "Structured CBT program targeting impulse control, emotional regulation, and trauma-informed coping."},
         "CBT program (PTSD)", "moderate", False, "draft", None, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         KENT_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (CP_KYLE_TRAUMA, PAT_KYLE, "Trauma-Informed Care & Attachment Assessment",
         {"text": "Childhood trauma history and attachment-disorder evaluation; trauma-focused therapy planning."},
         "Trauma / attachment", "moderate", False, "active", THREE_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         PRINCE_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (CP_DENT_BURN, PAT_DENT, "Major Depressive Disorder with Trauma Features",
         {"text": "Recurrent MDD with prominent trauma features and somatic complaints following a disfiguring assault; ongoing antidepressant management and trauma-focused therapy."},
         "MDD with trauma features", "severe", False, "active", ONE_MONTH_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         WAYNE_PROVIDER, None, ONE_MONTH_AGO, NOW),
        (CP_DENT_PSYCH, PAT_DENT, "Dissociative Identity Assessment",
         {"text": "Assessment and management of dissociative identity features following severe trauma."},
         "Dissociative Identity Disorder", "severe", False, "active", THREE_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         KENT_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (CP_ISLEY_TOX, PAT_ISLEY, "Substance Use Disorder & Co-occurring Anxiety",
         {"text": "Substance use disorder evaluation with co-occurring generalized anxiety and OCD-spectrum features; abstinence + harm-reduction plan."},
         "SUD + co-occurring anxiety", "moderate", False, "active", TWO_WEEKS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         ALLEN_PROVIDER, None, TWO_WEEKS_AGO, NOW),
        (CP_NYGMA_COMP, PAT_NYGMA, "Obsessive-Compulsive Disorder Evaluation",
         {"text": "OCD-spectrum disorder evaluation with forensic-history component; ERP therapy planning."},
         "OCD", "moderate", False, "active", ONE_WEEK_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         STONE_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (CP_COBBLEPOT_RESP, PAT_COBBLEPOT, "Persistent Depressive Disorder & Sleep Disturbance",
         {"text": "Persistent Depressive Disorder (dysthymia) with chronic insomnia; CBT-I plus medication review."},
         "Persistent Depressive Disorder + Insomnia", "moderate", False, "active", FIVE_DAYS_AGO, None, _nj, _nj, _nj, _nj, _nj, _nj, _nj,
         CURRY_PROVIDER, None, FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "care_plans", cp_cols, care_plans)

    # ── Episodes (8) ──
    ep_cols = [
        "id", "care_plan_id", "title", "description", "status",
        "period_start", "period_end", "created_by", "deleted_at", "created_at", "updated_at",
    ]
    episodes = [
        (EP_QUINN_PSYCH, CP_QUINN_PSYCH, "Complex PTSD Rehabilitation Program",
         "Complex PTSD with dissociative features following prolonged exposure to psychological manipulation.",
         "active", THREE_WEEKS_AGO, None, KENT_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (EP_QUINN_REHAB, CP_QUINN_REHAB, "Cognitive Behavioral Therapy Program",
         "Structured CBT program targeting impulse control, emotional regulation, and trauma-informed coping.",
         "planned", None, None, KENT_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (EP_KYLE_TRAUMA, CP_KYLE_TRAUMA, "Trauma-Informed Care & Attachment Assessment",
         "Childhood trauma and attachment-disorder evaluation; trauma-focused therapy planning.",
         "active", THREE_WEEKS_AGO, None, PRINCE_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (EP_DENT_BURN, CP_DENT_BURN, "Major Depressive Disorder with Trauma Features",
         "Recurrent MDD with prominent trauma features and somatic complaints following a disfiguring assault.",
         "active", ONE_MONTH_AGO, None, WAYNE_PROVIDER, None, ONE_MONTH_AGO, NOW),
        (EP_DENT_PSYCH, CP_DENT_PSYCH, "Dissociative Identity Assessment",
         "Assessment and management of dissociative identity features following severe trauma.",
         "active", THREE_WEEKS_AGO, None, KENT_PROVIDER, None, THREE_WEEKS_AGO, NOW),
        (EP_ISLEY_TOX, CP_ISLEY_TOX, "Substance Use Disorder & Co-occurring Anxiety",
         "Substance use disorder evaluation with co-occurring GAD and OCD-spectrum features.",
         "active", TWO_WEEKS_AGO, None, ALLEN_PROVIDER, None, TWO_WEEKS_AGO, NOW),
        (EP_NYGMA_COMP, CP_NYGMA_COMP, "Obsessive-Compulsive Disorder Evaluation",
         "OCD-spectrum disorder evaluation with forensic-history component; ERP therapy planning.",
         "active", ONE_WEEK_AGO, None, STONE_PROVIDER, None, ONE_WEEK_AGO, NOW),
        (EP_COBBLEPOT_RESP, CP_COBBLEPOT_RESP, "Persistent Depressive Disorder & Sleep Disturbance",
         "Persistent Depressive Disorder (dysthymia) with chronic insomnia; CBT-I plus medication review.",
         "active", FIVE_DAYS_AGO, None, CURRY_PROVIDER, None, FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "episodes", ep_cols, episodes)

    # ── Tasks (18) — episode-scoped ──
    tsk_cols = [
        "id", "episode_id", "task_type", "title", "description",
        "notes", "assessment_instance_id", "scheduled_at", "started_at",
        "status", "priority", "assigned_to", "due_at", "completed_at",
        "created_by", "created_at", "updated_at",
    ]
    tasks = [
        # Quinn psych
        (TSK_1, EP_QUINN_PSYCH, "clinical_review", "Complete PTSD diagnostic workup",
         "Finalize PCL-5 and CAPS-5 results.",
         None, None, None, None,
         "completed", "urgent", KENT_PROVIDER,
         THREE_WEEKS_AGO + timedelta(days=2), THREE_WEEKS_AGO + timedelta(days=1),
         KENT_PROVIDER, THREE_WEEKS_AGO, NOW),
        (TSK_2, EP_QUINN_PSYCH, "clinical_review", "Review CBT session progress",
         "Evaluate emotional regulation improvement.",
         None, None, None, None,
         "in-progress", "routine", KENT_PROVIDER,
         NOW + timedelta(days=3), None, KENT_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_3, EP_QUINN_PSYCH, "documentation", "Update treatment plan",
         "Document CBT milestones and adjust intervention schedule.",
         None, None, None, None,
         "requested", "routine", PRINCE_PROVIDER,
         NOW + timedelta(days=5), None, KENT_PROVIDER, ONE_WEEK_AGO, NOW),

        # Kyle trauma
        (TSK_4, EP_KYLE_TRAUMA, "clinical_review", "Analyze attachment patterns",
         "Complete ACE score and interpret in context of presenting symptoms.",
         None, None, None, None,
         "completed", "urgent", PRINCE_PROVIDER,
         TWO_WEEKS_AGO + timedelta(days=3), TWO_WEEKS_AGO + timedelta(days=2),
         PRINCE_PROVIDER, THREE_WEEKS_AGO, NOW),
        (TSK_5, EP_KYLE_TRAUMA, "orders", "Schedule EMDR sessions",
         "Coordinate 8-session EMDR protocol.",
         None, None, None, None,
         "requested", "routine", PRINCE_PROVIDER,
         NOW + timedelta(days=4), None, PRINCE_PROVIDER, ONE_WEEK_AGO, NOW),

        # Dent MDD + trauma
        (TSK_6, EP_DENT_BURN, "clinical_review", "Assess depression severity & plan trauma-focused therapy",
         "Score PHQ-9 and PCL-5; outline trauma-focused CBT staging plan.",
         None, None, None, None,
         "completed", "stat", WAYNE_PROVIDER,
         ONE_MONTH_AGO + timedelta(days=2), ONE_MONTH_AGO + timedelta(days=1),
         WAYNE_PROVIDER, ONE_MONTH_AGO, NOW),
        (TSK_7, EP_DENT_BURN, "documentation", "Document antidepressant trial response",
         "Record SSRI response (partial — moving to augmentation) and outline phase 2 plan.",
         None, None, None, None,
         "completed", "routine", WAYNE_PROVIDER,
         TWO_WEEKS_AGO + timedelta(days=3), TWO_WEEKS_AGO + timedelta(days=2),
         WAYNE_PROVIDER, TWO_WEEKS_AGO, NOW),
        (TSK_8, EP_DENT_BURN, "orders", "Order pharmacogenomic panel for augmentation strategy",
         "Pharmacogenomic testing to inform SSRI / atypical antipsychotic augmentation choice.",
         None, None, None, None,
         "requested", "urgent", ALLEN_PROVIDER,
         NOW + timedelta(days=7), None, WAYNE_PROVIDER, TWO_WEEKS_AGO, NOW),

        # Dent psych
        (TSK_9, EP_DENT_PSYCH, "clinical_review", "Document identity state observations",
         "Record behavioral markers for each observed identity state.",
         None, None, None, None,
         "in-progress", "urgent", KENT_PROVIDER,
         ONE_WEEK_AGO + timedelta(days=5), None, KENT_PROVIDER, TWO_WEEKS_AGO, NOW),
        (TSK_10, EP_DENT_PSYCH, "consent", "Obtain consent for psychiatric filming",
         "Informed consent for video-recording sessions for diagnostic review.",
         None, None, None, None,
         "requested", "routine", KENT_PROVIDER,
         NOW + timedelta(days=3), None, KENT_PROVIDER, ONE_WEEK_AGO, NOW),

        # Isley SUD + co-occurring anxiety
        (TSK_11, EP_ISLEY_TOX, "orders", "Order substance use & anxiety screening battery",
         "AUDIT, DAST-10, GAD-7 and OCD-spectrum screen at intake.",
         None, None, None, None,
         "in-progress", "urgent", ALLEN_PROVIDER,
         NOW + timedelta(days=2), None, ALLEN_PROVIDER, TWO_WEEKS_AGO, NOW),
        (TSK_12, EP_ISLEY_TOX, "clinical_review", "Review baseline screening results",
         "Interpret AUDIT / DAST scores and identify co-occurring anxiety severity.",
         None, None, None, None,
         "requested", "urgent", STONE_PROVIDER,
         NOW + timedelta(days=5), None, ALLEN_PROVIDER, ONE_WEEK_AGO, NOW),

        # Nygma OCD
        (TSK_13, EP_NYGMA_COMP, "clinical_review", "Prepare OCD assessment battery",
         "Prepare Y-BOCS and OCI-R; supplemental forensic-history review.",
         None, None, None, None,
         "requested", "routine", STONE_PROVIDER,
         NOW + timedelta(days=2), None, STONE_PROVIDER, ONE_WEEK_AGO, NOW),
        (TSK_14, EP_NYGMA_COMP, "consent", "Obtain informed consent",
         "Consent for psychiatric evaluation with forensic-history review.",
         None, None, None, None,
         "draft", "routine", STONE_PROVIDER,
         NOW + timedelta(days=2), None, STONE_PROVIDER, ONE_WEEK_AGO, NOW),

        # Cobblepot persistent depressive disorder + insomnia
        (TSK_15, EP_COBBLEPOT_RESP, "orders", "Order sleep diary & ISI battery",
         "Insomnia Severity Index + 2-week sleep diary intake.",
         None, None, None, None,
         "requested", "urgent", CURRY_PROVIDER,
         NOW + timedelta(days=2), None, CURRY_PROVIDER, FIVE_DAYS_AGO, NOW),
        (TSK_16, EP_COBBLEPOT_RESP, "clinical_review", "Interpret PHQ-9 & ISI results",
         "Analyze PHQ-9 and ISI trends to confirm persistent depressive features and chronic insomnia.",
         None, None, None, None,
         "in-progress", "urgent", CURRY_PROVIDER,
         THREE_DAYS_AGO + timedelta(days=3), None, CURRY_PROVIDER, THREE_DAYS_AGO, NOW),
        (TSK_17, EP_COBBLEPOT_RESP, "clinical_review", "Plan CBT-I + medication review",
         "Plan CBT-I rollout and review current sleep medications for tapering.",
         None, None, None, None,
         "draft", "routine", CURRY_PROVIDER,
         NOW + timedelta(days=12), None, CURRY_PROVIDER, THREE_DAYS_AGO, NOW),

        # Cross-encounter
        (TSK_18, EP_QUINN_PSYCH, "referral", "Coordinate with social services",
         "Arrange post-discharge support and community integration.",
         None, None, None, None,
         "on-hold", "routine", PRINCE_PROVIDER,
         NOW + timedelta(days=14), None, KENT_PROVIDER, TWO_WEEKS_AGO, NOW),
    ]
    await _tenant_upsert(session, "tasks", tsk_cols, tasks)

    # ── Care teams (7) ──
    ct_cols = ["id", "care_plan_id", "name", "status", "managing_provider_id",
               "period_start", "created_by", "created_at", "updated_at"]
    care_teams = [
        (CT_QUINN_PSYCH, CP_QUINN_PSYCH, "Quinn Complex-PTSD Care Team",
         "active", KENT_PROVIDER, THREE_WEEKS_AGO, KENT_PROVIDER, THREE_WEEKS_AGO, NOW),
        (CT_KYLE_TRAUMA, CP_KYLE_TRAUMA, "Kyle Trauma & Attachment Team",
         "active", PRINCE_PROVIDER, THREE_WEEKS_AGO, PRINCE_PROVIDER, THREE_WEEKS_AGO, NOW),
        (CT_DENT_BURN, CP_DENT_BURN, "Dent MDD & Trauma Care Team",
         "active", WAYNE_PROVIDER, ONE_MONTH_AGO, WAYNE_PROVIDER, ONE_MONTH_AGO, NOW),
        (CT_DENT_PSYCH, CP_DENT_PSYCH, "Dent Dissociative Assessment Team",
         "active", KENT_PROVIDER, THREE_WEEKS_AGO, KENT_PROVIDER, THREE_WEEKS_AGO, NOW),
        (CT_ISLEY_TOX, CP_ISLEY_TOX, "Isley SUD & Anxiety Team",
         "active", ALLEN_PROVIDER, TWO_WEEKS_AGO, ALLEN_PROVIDER, TWO_WEEKS_AGO, NOW),
        (CT_NYGMA_COMP, CP_NYGMA_COMP, "Nygma OCD Assessment Team",
         "active", STONE_PROVIDER, ONE_WEEK_AGO, STONE_PROVIDER, ONE_WEEK_AGO, NOW),
        (CT_COBBLEPOT, CP_COBBLEPOT_RESP, "Cobblepot PDD & Sleep Team",
         "active", CURRY_PROVIDER, FIVE_DAYS_AGO, CURRY_PROVIDER, FIVE_DAYS_AGO, NOW),
    ]
    await _tenant_upsert(session, "care_teams", ct_cols, care_teams)

    # ── Care team members (21) ──
    ctm_cols = [
        "id", "care_team_id", "provider_id", "role_in_team", "is_lead", "responsibility",
        "period_start", "added_by", "added_at",
    ]
    members = [
        (CTM_1,  CT_QUINN_PSYCH, KENT_PROVIDER,   "primary_physician", True,
         "Complex-PTSD lead", THREE_WEEKS_AGO, KENT_PROVIDER,   THREE_WEEKS_AGO),
        (CTM_2,  CT_QUINN_PSYCH, PRINCE_PROVIDER,  "therapist", False,
         "Trauma-focused therapy", THREE_WEEKS_AGO, KENT_PROVIDER,   THREE_WEEKS_AGO),
        (CTM_3,  CT_QUINN_PSYCH, WAYNE_PROVIDER,   "consulting_specialist", False,
         "Administrative consult", TWO_WEEKS_AGO,  KENT_PROVIDER,   TWO_WEEKS_AGO),

        (CTM_4,  CT_KYLE_TRAUMA, PRINCE_PROVIDER, "primary_physician", True,
         "Trauma & attachment lead", THREE_WEEKS_AGO, PRINCE_PROVIDER, THREE_WEEKS_AGO),
        (CTM_5,  CT_KYLE_TRAUMA, KENT_PROVIDER,   "support_clinician", False,
         "Co-assessment", THREE_WEEKS_AGO, PRINCE_PROVIDER, THREE_WEEKS_AGO),
        (CTM_6,  CT_KYLE_TRAUMA, WAYNE_PROVIDER,  "administrative_lead", False,
         "Program oversight", TWO_WEEKS_AGO,   WAYNE_PROVIDER,  TWO_WEEKS_AGO),

        (CTM_7,  CT_DENT_BURN, WAYNE_PROVIDER, "primary_physician", True,
         "MDD + trauma-focused care lead", ONE_MONTH_AGO, WAYNE_PROVIDER, ONE_MONTH_AGO),
        (CTM_8,  CT_DENT_BURN, ALLEN_PROVIDER, "specialist", False,
         "Psychopharmacology", ONE_MONTH_AGO, WAYNE_PROVIDER, ONE_MONTH_AGO),
        (CTM_9,  CT_DENT_BURN, STONE_PROVIDER, "consulting_specialist", False,
         "Behavioral activation consult", TWO_WEEKS_AGO, WAYNE_PROVIDER, TWO_WEEKS_AGO),

        (CTM_10, CT_DENT_PSYCH, KENT_PROVIDER,   "primary_physician", True,
         "Dissociative assessment lead", THREE_WEEKS_AGO, KENT_PROVIDER,   THREE_WEEKS_AGO),
        (CTM_11, CT_DENT_PSYCH, PRINCE_PROVIDER,  "therapist", False,
         "Therapy support", THREE_WEEKS_AGO, KENT_PROVIDER,   THREE_WEEKS_AGO),
        (CTM_12, CT_DENT_PSYCH, WAYNE_PROVIDER,   "administrative_lead", False,
         "Care coordination", TWO_WEEKS_AGO,   WAYNE_PROVIDER,  TWO_WEEKS_AGO),

        (CTM_13, CT_ISLEY_TOX, ALLEN_PROVIDER, "primary_physician", True,
         "SUD + anxiety lead", TWO_WEEKS_AGO,   ALLEN_PROVIDER, TWO_WEEKS_AGO),
        (CTM_14, CT_ISLEY_TOX, STONE_PROVIDER, "specialist", False,
         "OCD-spectrum consult", TWO_WEEKS_AGO,   ALLEN_PROVIDER, TWO_WEEKS_AGO),
        (CTM_15, CT_ISLEY_TOX, CURRY_PROVIDER, "support_clinician", False,
         "Sleep & relapse-prevention support", ONE_WEEK_AGO,    ALLEN_PROVIDER, ONE_WEEK_AGO),

        (CTM_16, CT_NYGMA_COMP, STONE_PROVIDER, "primary_physician", True,
         "OCD / forensic psychiatry lead", ONE_WEEK_AGO,  STONE_PROVIDER, ONE_WEEK_AGO),
        (CTM_17, CT_NYGMA_COMP, KENT_PROVIDER,  "consulting_specialist", False,
         "General psych consult", ONE_WEEK_AGO,  STONE_PROVIDER, ONE_WEEK_AGO),
        (CTM_18, CT_NYGMA_COMP, WAYNE_PROVIDER, "administrative_lead", False,
         "Legal / oversight", ONE_WEEK_AGO,  WAYNE_PROVIDER, ONE_WEEK_AGO),

        (CTM_19, CT_COBBLEPOT, CURRY_PROVIDER, "primary_physician", True,
         "PDD + insomnia lead", FIVE_DAYS_AGO, CURRY_PROVIDER, FIVE_DAYS_AGO),
        (CTM_20, CT_COBBLEPOT, ALLEN_PROVIDER, "support_clinician", False,
         "Sleep-medication review liaison", FIVE_DAYS_AGO, CURRY_PROVIDER, FIVE_DAYS_AGO),
        (CTM_21, CT_COBBLEPOT, STONE_PROVIDER, "specialist", False,
         "CBT-I therapist consult", THREE_DAYS_AGO, CURRY_PROVIDER, THREE_DAYS_AGO),
    ]
    await _tenant_upsert(session, "care_team_members", ctm_cols, members)

    # ── Care plan access policy ──
    ap_cols = [
        "id", "care_plan_id", "access_model", "break_glass_enabled", "require_reason",
        "break_glass_duration_hours", "notify_patient", "allow_revoke", "created_at", "updated_at",
    ]
    await _tenant_upsert(session, "care_plan_access_policies", ap_cols, [
        (APOLICY, None, "org_wide", True, True, 8, True, True, ONE_MONTH_AGO, NOW),
    ])

    # ── Break-glass grants (1) ──
    bg_cols = ["id", "patient_id", "granted_to_id", "reason",
               "granted_at", "expires_at", "revoked_at", "revoked_by", "created_at"]
    await _tenant_upsert(session, "break_glass_grants", bg_cols, [
        (BG_WAYNE_DENT, PAT_DENT, WAYNE_PROVIDER,
         "Emergency psychiatric evaluation — patient exhibiting acute dissociative episode",
         TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=8), None, None, TWO_WEEKS_AGO),
    ])

    # ── Break-glass access log ──
    bgal_cols = [
        "id", "grant_id", "requester_id", "session_start", "session_end", "ip_address",
        "user_agent", "resources_accessed", "access_count", "duration_seconds", "created_at",
    ]
    access_logs = [
        (ALOG_1, BG_WAYNE_DENT, WAYNE_PROVIDER, TWO_WEEKS_AGO, TWO_WEEKS_AGO + timedelta(hours=1),
         "172.16.0.1", "Mozilla/5.0",
         json.dumps([{"type": "patient", "id": str(PAT_DENT)}, {"type": "care_plan", "id": str(CP_DENT_PSYCH)}]),
         3, 3600, TWO_WEEKS_AGO),
        (ALOG_2, BG_WAYNE_DENT, WAYNE_PROVIDER, TWO_WEEKS_AGO + timedelta(hours=2), TWO_WEEKS_AGO + timedelta(hours=2, minutes=30),
         "172.16.0.1", None,
         json.dumps([{"type": "patient", "id": str(PAT_DENT)}]), 2, 900, TWO_WEEKS_AGO + timedelta(hours=2)),
        (ALOG_3, BG_WAYNE_DENT, WAYNE_PROVIDER, TWO_WEEKS_AGO + timedelta(minutes=15), TWO_WEEKS_AGO + timedelta(minutes=40),
         "172.16.0.10", "curl/8.0",
         json.dumps([{"type": "episode", "id": str(EP_DENT_PSYCH)}]), 1, 1500, TWO_WEEKS_AGO + timedelta(minutes=15)),
        (ALOG_4, BG_WAYNE_DENT, WAYNE_PROVIDER, TWO_WEEKS_AGO - timedelta(days=1), TWO_WEEKS_AGO - timedelta(days=1) + timedelta(minutes=20),
         "172.16.0.1", "Mozilla/5.0", json.dumps([]), 0, 1200, TWO_WEEKS_AGO - timedelta(days=1)),
        (ALOG_5, BG_WAYNE_DENT, WAYNE_PROVIDER, TWO_WEEKS_AGO + timedelta(hours=4), None,
         "172.16.0.1", "Mozilla/5.0",
         json.dumps([{"type": "document", "id": str(DOC_DENT)}]), 1, None, TWO_WEEKS_AGO + timedelta(hours=4)),
        (ALOG_6, BG_WAYNE_DENT, WAYNE_PROVIDER, TWO_WEEKS_AGO + timedelta(hours=5), TWO_WEEKS_AGO + timedelta(hours=5, minutes=10),
         "172.16.0.1", None,
         json.dumps([{"type": "care_plan", "id": str(CP_DENT_BURN)}]), 2, 600, TWO_WEEKS_AGO + timedelta(hours=5)),
    ]
    await _tenant_upsert(session, "break_glass_access_log", bgal_cols, access_logs)

    # ── Documents (3) ──
    doc_cols = ["id", "patient_id", "care_plan_id", "filename", "file_type",
                "storage_path", "document_hash", "document_type", "status",
                "document_source", "uploaded_by", "uploaded_at", "created_at", "updated_at"]
    documents = [
        (DOC_QUINN, PAT_QUINN, CP_QUINN_PSYCH,
         "quinzel_complex_ptsd_intake.pdf", "application/pdf",
         "/documents/tenant_justice-league/quinzel_complex_ptsd_intake.pdf",
         "sha256:jl_quinn_001", "clinical_record", "uploaded", "upload",
         KENT_PROVIDER, THREE_WEEKS_AGO, THREE_WEEKS_AGO, NOW),
        (DOC_DENT, PAT_DENT, CP_DENT_BURN,
         "dent_mdd_trauma_intake_summary.pdf", "application/pdf",
         "/documents/tenant_justice-league/dent_mdd_trauma_intake_summary.pdf",
         "sha256:jl_dent_002", "clinical_record", "uploaded", "upload",
         WAYNE_PROVIDER, ONE_MONTH_AGO, ONE_MONTH_AGO, NOW),
        (DOC_ISLEY, PAT_ISLEY, CP_ISLEY_TOX,
         "isley_sud_anxiety_screening_baseline.pdf", "application/pdf",
         "/documents/tenant_justice-league/isley_sud_anxiety_screening_baseline.pdf",
         "sha256:jl_isley_003", "lab_report", "uploaded", "upload",
         ALLEN_PROVIDER, ONE_WEEK_AGO, ONE_WEEK_AGO, NOW),
    ]
    await _tenant_upsert(session, "documents", doc_cols, documents)

    print("  -> Tenant schema (tenant_justice-league) seeded.")


async def seed_report_templates(session: AsyncSession) -> None:
    """Seed Justice-League-flavoured report templates.

    Three demos plus one cross-seed override:

    * ``forensic_evaluation`` (org=JL) — v1.0.0 retired, v2.0.0 approved.
      Showcases supersession + the QA-flavoured block catalog.
    * ``peer_review``         (org=JL) — pending_review.
      Showcases the review-queue state and the ``qa_checks`` /
      ``clinical_coherence`` / ``model_improvements`` blocks.
    * ``clinical_report``     (org=JL override) — approved.
      Demonstrates that the same canonical code resolves to a
      different theme/header for a different tenant. Depends on the
      Avengers seed having created the ``clinical_report`` template
      row first; we guard against that and skip the override gracefully
      if the parent row is missing.
    """
    print("\n  [Governance] Seeding report templates (Justice League)...")

    # ── 1) Templates owned by JL ─────────────────────────────────────────
    tmpl_cols = ["id", "code", "name", "description", "active_version_id", "created_by", "created_at", "updated_at"]
    templates = [
        (TMPL_FORENSIC, "forensic_evaluation", "Forensic Evaluation",
         "Forensic-grade evaluation report — formal layout for court / regulatory submissions. "
         "v1.0.0 retired in favour of v2.0.0.",
         TMPLV_FORENSIC_20, WAYNE_ACCOUNT, ONE_MONTH_AGO, ONE_WEEK_AGO),
        (TMPL_PEER_REVIEW, "peer_review", "Peer Review Worksheet",
         "Internal worksheet used to peer-review a clinical case. Surfaces QA, "
         "coherence, completeness, and improvement suggestions.",
         None, PRINCE_ACCOUNT, TWO_WEEKS_AGO, ONE_WEEK_AGO),
    ]
    await _upsert(session, "report_templates", tmpl_cols, templates)

    # ── 2) Configs ───────────────────────────────────────────────────────
    cfg_forensic_v1 = _template_config(
        enabled_blocks=[
            "subject", "clinical_impressions", "clinician_themes", "integrity",
        ],
        primary_color="#1F2937",
        font_family="IBM Plex Serif",
        header_text="Justice League — Forensic Evaluation (DRAFT FORMAT)",
        footer_text="Retired template — superseded by v2.0.0.",
    )

    cfg_forensic_v2 = _template_config(
        enabled_blocks=[
            "subject", "clinical_impressions", "clinician_themes",
            "completeness_check", "spec_compliance", "integrity", "about_report",
        ],
        block_config={
            "completeness_check": {"hide_passed_checks": False},
            "spec_compliance": {"hide_passed_checks": False},
        },
        primary_color="#111827",
        accent_color="#FBBF24",
        font_family="IBM Plex Serif",
        page_size="Letter",
        margin_mm=22,
        header_text="Justice League — Forensic Evaluation",
        footer_text="Forensic-grade. Submission to court must include addendums.",
        disclaimer_html=(
            "<p><strong>Forensic notice:</strong> Prepared for legal proceedings. "
            "Distribution restricted to counsel of record and the issuing clinician.</p>"
        ),
    )

    cfg_peer_review = _template_config(
        enabled_blocks=[
            "subject", "qa_checks", "clinical_coherence",
            "completeness_check", "model_improvements", "about_report",
        ],
        block_config={
            "qa_checks": {"hide_passed_checks": True},
            "clinical_coherence": {"hide_passed_checks": False},
        },
        primary_color="#0EA5E9",
        accent_color="#A5F3FC",
        header_text="Peer Review Worksheet",
        footer_text="Internal use only. Not part of the patient record.",
        web_interactive=True,
        include_appendix=False,
    )

    cfg_jl_clinical_override = _template_config(
        enabled_blocks=[
            "subject", "clinical_impressions", "additional_pathways", "signals",
            "safety", "coverage", "integrity", "appendix_interview_log",
        ],
        block_config={
            "clinical_impressions": {"show_icd10": True, "show_narrative_quotes": True},
            "safety": {"hide_below_severity": "low"},
            "appendix_interview_log": {"collapse_by_default": False},
        },
        primary_color="#1D4ED8",
        accent_color="#FACC15",
        font_family="Inter",
        header_text="Justice League — Clinical Assessment",
        footer_text="Justice League — clinical decision support. Confidential.",
        disclaimer_html=(
            "<p><strong>Watchtower CDS:</strong> Clinical decision support generated by "
            "the Insight engine. Not a diagnosis or treatment plan.</p>"
        ),
    )

    # ── 3) Versions (all org-scope; clinical_report override depends on
    #       the Avengers-seeded parent template row existing) ─────────────
    ver_cols = [
        "id", "template_id", "version", "version_number",
        "template_type", "category", "content_type", "content_html", "theme_name",
        "sections_json", "bindings_json",
        "scope", "org_id", "config_json",
        "status",
        "submitted_at", "submitted_by", "reviewed_at", "reviewed_by", "review_notes",
        "retired_at", "retired_by", "created_by", "created_at", "updated_at",
    ]

    versions: list[tuple] = [
        # ── forensic_evaluation v1.0.0 — JL org / retired ──
        (TMPLV_FORENSIC_10, TMPL_FORENSIC, "1.0.0", 1,
         "forensic_evaluation", "forensic", "jinja2", None, "default",
         None, None,
         "org", ORG_ID, cfg_forensic_v1,
         "retired",
         ONE_MONTH_AGO, WAYNE_ACCOUNT, ONE_MONTH_AGO, PRINCE_ACCOUNT,
         "Initial forensic template — retired after CDS review board feedback.",
         TWO_WEEKS_AGO, PRINCE_ACCOUNT, WAYNE_ACCOUNT, ONE_MONTH_AGO, TWO_WEEKS_AGO),
        # ── forensic_evaluation v2.0.0 — JL org / approved ──
        (TMPLV_FORENSIC_20, TMPL_FORENSIC, "2.0.0", 2,
         "forensic_evaluation", "forensic", "jinja2", None, "default",
         None, None,
         "org", ORG_ID, cfg_forensic_v2,
         "approved",
         TWO_WEEKS_AGO, WAYNE_ACCOUNT, ONE_WEEK_AGO, PRINCE_ACCOUNT,
         "Approved forensic template — adds QA + spec compliance sections.",
         None, None, WAYNE_ACCOUNT, TWO_WEEKS_AGO, ONE_WEEK_AGO),
        # ── peer_review v1.0.0 — JL org / pending_review ──
        (TMPLV_PEER_REVIEW_10, TMPL_PEER_REVIEW, "1.0.0", 1,
         "peer_review", "internal_qa", "jinja2", None, "default",
         None, None,
         "org", ORG_ID, cfg_peer_review,
         "pending_review",
         FIVE_DAYS_AGO, PRINCE_ACCOUNT, None, None, None,
         None, None, PRINCE_ACCOUNT, ONE_WEEK_AGO, FIVE_DAYS_AGO),
    ]
    await _upsert_template_versions(session, ver_cols, versions)

    # ── 4) Cross-seed: JL org override of the Avengers-owned canonical
    #       `clinical_report` template. Skip gracefully if Avengers seed
    #       hasn't run yet (avoids an FK error on a partial dev run). ────
    parent_check = await session.execute(
        text(
            'SELECT 1 FROM "shared"."report_templates" '
            "WHERE id = :tpl_id AND code = :tpl_code"
        ),
        {"tpl_id": str(AVG_TMPL_CLINICAL_REPORT), "tpl_code": "clinical_report"},
    )
    if parent_check.scalar_one_or_none() is None:
        print(
            "  -> Skipped clinical_report JL override — parent template row not found "
            "(run avengers_seed.py first)."
        )
    else:
        jl_override = [(
            TMPLV_JL_CLINICAL_REPORT, AVG_TMPL_CLINICAL_REPORT, "1.0.0-justiceleague", 3,
            "clinical_report", "mental_health", "jinja2", None, "default",
            None, None,
            "org", ORG_ID, cfg_jl_clinical_override,
            "approved",
            TWO_WEEKS_AGO, WAYNE_ACCOUNT, ONE_WEEK_AGO, PRINCE_ACCOUNT,
            "Justice League org override — Watchtower-branded clinical report.",
            None, None, WAYNE_ACCOUNT, TWO_WEEKS_AGO, ONE_WEEK_AGO,
        )]
        await _upsert_template_versions(session, ver_cols, jl_override)
        print(
            "  -> clinical_report JL override seeded "
            "(version_number=3, scope=org, status=approved)."
        )

    print(
        "  -> Report templates seeded "
        "(2 JL templates, 3 versions: 1 retired, 1 approved, 1 pending; +1 cross-seed override)."
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> None:
    print("==> Justice League seed — populating dev database")
    print(f"    DB: {settings.database_url.split('@')[1] if '@' in settings.database_url else settings.database_url}")

    engine = create_async_engine(settings.database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        async with session.begin():
            await seed_shared(session)
            await seed_report_templates(session)
            await seed_tenant(session)

    await engine.dispose()
    print("==> Justice League seed complete.")


if __name__ == "__main__":
    asyncio.run(main())
