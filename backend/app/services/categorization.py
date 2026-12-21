"""Kategori deterministik (FR-6): kecocokan persis alias ternormalisasi. Tanpa fuzzy, tanpa LLM (ADR 0002)."""
from typing import NamedTuple

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.services.merchants import normalize_merchant


class AliasHit(NamedTuple):
    merchant_id: int
    default_category_id: int | None


def by_alias(conn: Connection, label: str | None) -> AliasHit | None:
    norm = normalize_merchant(label or "")
    if not norm:
        return None
    row = conn.execute(
        text(
            """SELECT m.id, m.default_category_id FROM merchant_alias a
               JOIN merchants m ON m.id = a.merchant_id WHERE a.alias_norm = :n"""
        ),
        {"n": norm},
    ).first()
    return AliasHit(row[0], row[1]) if row else None
