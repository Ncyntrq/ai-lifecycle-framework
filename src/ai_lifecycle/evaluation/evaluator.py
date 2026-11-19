"""Deterministic Core Quality Gate policy evaluator; zero DB or Workflow dependencies."""

import math
from collections.abc import Mapping

from pydantic import ValidationError

from ai_lifecycle.domain_contract import CombinationRule, ComparisonOperator
from ai_lifecycle.evaluation.contracts import (
    EvaluatedCondition,
    QualityGateDecision,
    _compare_values,
)
from ai_lifecycle.evaluation.errors import (
    QualityGateMissingMetricError,
    QualityGateTechnicalError,
)
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot


class QualityGateEvaluator:
    """Evaluate a declarative QualityGatePolicySnapshot against observed metrics."""

    @staticmethod
    def evaluate(
        metrics: Mapping[str, float],
        policy: QualityGatePolicySnapshot,
    ) -> tuple[QualityGateDecision, tuple[EvaluatedCondition, ...]]:
        if not isinstance(policy, QualityGatePolicySnapshot):
            raise QualityGateTechnicalError("Expected QualityGatePolicySnapshot")
        try:
            validated_policy = QualityGatePolicySnapshot.model_validate(
                policy.model_dump(warnings=False)
            )
        except (ValidationError, ValueError, TypeError) as exc:
            raise QualityGateTechnicalError("Invalid QualityGatePolicy definition") from exc

        if not isinstance(metrics, Mapping):
            raise QualityGateTechnicalError("Evaluation metrics must be a mapping")
        if validated_policy.combination_rule is not CombinationRule.ALL:
            raise QualityGateTechnicalError(
                f"Unsupported combination rule: {validated_policy.combination_rule}"
            )

        evaluated: list[EvaluatedCondition] = []
        for condition in validated_policy.conditions:
            metric_name = condition.metric
            if metric_name not in metrics:
                raise QualityGateMissingMetricError(metric_name, "missing")
            raw_value = metrics[metric_name]
            if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float)):
                raise QualityGateMissingMetricError(metric_name, "non-numeric")
            observed = float(raw_value)
            if not math.isfinite(observed):
                raise QualityGateMissingMetricError(metric_name, "non-finite")

            threshold = float(condition.threshold)
            if not math.isfinite(threshold):
                raise QualityGateTechnicalError(
                    f"Policy threshold for '{metric_name}' must be finite"
                )
            passed = _compare_values(observed, ComparisonOperator(condition.operator), threshold)
            evaluated.append(
                EvaluatedCondition(
                    metric=metric_name,
                    operator=ComparisonOperator(condition.operator),
                    threshold=threshold,
                    observed_value=observed,
                    passed=passed,
                )
            )

        decision = (
            QualityGateDecision.PASS
            if all(item.passed for item in evaluated)
            else QualityGateDecision.FAIL
        )
        return decision, tuple(evaluated)
