import uuid


class EvaluationError(Exception):
    """Base error for the Evaluation module."""


class QualityGatePolicyNotFoundError(EvaluationError):
    def __init__(self, policy_id: uuid.UUID) -> None:
        super().__init__(f"QualityGatePolicy not found: {policy_id}")


class DuplicateQualityGatePolicyError(EvaluationError):
    def __init__(self, policy_key: str, version: str) -> None:
        super().__init__(f"QualityGatePolicy already registered: {policy_key}:{version}")


class QualityGatePolicyDisabledError(EvaluationError):
    def __init__(self, policy_id: uuid.UUID) -> None:
        super().__init__(f"QualityGatePolicy is disabled: {policy_id}")
