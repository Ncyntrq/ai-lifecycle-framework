"""Domain and query exceptions owned by the Audit and Provenance module."""

import uuid


class AuditProvenanceError(Exception):
    """Base error for the Audit and Provenance module."""


class AuditEventNotFoundError(AuditProvenanceError):
    """Raised when an exact AuditEvent identifier does not exist."""

    def __init__(self, event_id: uuid.UUID) -> None:
        self.event_id = event_id
        super().__init__(f"AuditEvent not found: {event_id}")


class ProvenanceTargetNotFoundError(AuditProvenanceError):
    """Raised when the root target entity of a provenance query does not exist."""

    def __init__(self, target_type: str, target_id: uuid.UUID | None = None) -> None:
        self.target_type = target_type
        self.target_id = target_id
        if target_id is not None:
            super().__init__(f"{target_type} not found: {target_id}")
        else:
            super().__init__(target_type)


class ProvenanceIntegrityError(AuditProvenanceError):
    """Raised when persisted lifecycle records violate expected provenance links."""
