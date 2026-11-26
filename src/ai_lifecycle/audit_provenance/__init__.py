"""Public interface of the Audit and Provenance module."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ai_lifecycle.audit_provenance.errors import (
    AuditEventNotFoundError,
    AuditProvenanceError,
    ProvenanceIntegrityError,
    ProvenanceTargetNotFoundError,
)
from ai_lifecycle.audit_provenance.events import (
    AuditEventSnapshot,
    AuditEventType,
    RecordAuditEventCommand,
)
from ai_lifecycle.audit_provenance.service import AuditCommandService, AuditQueryService

if TYPE_CHECKING:
    from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
    from ai_lifecycle.audit_provenance.schemas import (
        ModelProvenanceView,
        ReviewDecisionProvenanceView,
        WorkflowProvenanceView,
    )

_PROVENANCE_EXPORTS = frozenset(
    {
        "ModelProvenanceView",
        "ProvenanceQueryService",
        "ReviewDecisionProvenanceView",
        "WorkflowProvenanceView",
    }
)


def __getattr__(name: str) -> Any:
    if name == "ProvenanceQueryService":
        from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService

        return ProvenanceQueryService
    if name in _PROVENANCE_EXPORTS:
        from ai_lifecycle.audit_provenance import schemas

        return getattr(schemas, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "AuditCommandService",
    "AuditEventNotFoundError",
    "AuditEventSnapshot",
    "AuditEventType",
    "AuditProvenanceError",
    "AuditQueryService",
    "ModelProvenanceView",
    "ProvenanceIntegrityError",
    "ProvenanceQueryService",
    "ProvenanceTargetNotFoundError",
    "RecordAuditEventCommand",
    "ReviewDecisionProvenanceView",
    "WorkflowProvenanceView",
]
