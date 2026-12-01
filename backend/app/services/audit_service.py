"""Audit logging service."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from backend.app.models.entities import AuditLog


def record_audit(
    db: Session,
    user_id: int | None,
    action: str,
    resource_type: str,
    resource_id: str | int,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an audit log record in the database."""
    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details_json=json.dumps(details or {}),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
