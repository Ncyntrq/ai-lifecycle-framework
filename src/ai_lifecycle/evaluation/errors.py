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


class EvaluationRunNotFoundError(EvaluationError):
    def __init__(self, evaluation_run_id: uuid.UUID) -> None:
        self.evaluation_run_id = evaluation_run_id
        super().__init__(f"EvaluationRun not found: {evaluation_run_id}")


class EvaluationResultNotFoundError(EvaluationError):
    def __init__(self, evaluation_result_id: uuid.UUID) -> None:
        self.evaluation_result_id = evaluation_result_id
        super().__init__(f"EvaluationResult not found: {evaluation_result_id}")


class QualityGateResultNotFoundError(EvaluationError):
    def __init__(self, quality_gate_result_id: uuid.UUID) -> None:
        self.quality_gate_result_id = quality_gate_result_id
        super().__init__(f"QualityGateResult not found: {quality_gate_result_id}")


class EvaluationConflictError(EvaluationError):
    """Evaluation state or P0 cardinality conflict."""


class EvaluationInputProvenanceError(EvaluationError):
    """Evaluation input provenance is inconsistent with pinned dataset or artifact."""


class QualityGateTechnicalError(EvaluationError):
    """Technical failure preventing valid Core Quality Gate policy evaluation."""


class QualityGateMissingMetricError(QualityGateTechnicalError):
    def __init__(self, metric: str, detail: str | None = None) -> None:
        self.metric = metric
        suffix = f" ({detail})" if detail else ""
        super().__init__(f"Required Quality Gate metric is missing or non-finite: {metric}{suffix}")


class DuplicateQualityGateResultError(EvaluationError):
    def __init__(self, evaluation_result_id: uuid.UUID) -> None:
        self.evaluation_result_id = evaluation_result_id
        super().__init__(
            f"QualityGateResult already exists for EvaluationResult: {evaluation_result_id}"
        )
