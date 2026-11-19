import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    QualityGateCondition,
)
from ai_lifecycle.evaluation.contracts import QualityGateDecision
from ai_lifecycle.evaluation.errors import (
    QualityGateMissingMetricError,
    QualityGateTechnicalError,
)
from ai_lifecycle.evaluation.evaluator import QualityGateEvaluator
from ai_lifecycle.evaluation.models import QualityGatePolicyStatus
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot


def make_policy(
    *conditions: QualityGateCondition,
    status: QualityGatePolicyStatus = QualityGatePolicyStatus.ACTIVE,
) -> QualityGatePolicySnapshot:
    return QualityGatePolicySnapshot(
        id=uuid.uuid4(),
        policy_key="cv-gate",
        version="1.0",
        conditions=conditions,
        combination_rule=CombinationRule.ALL,
        status=status,
        created_at=datetime.now(UTC),
        created_by=uuid.uuid4(),
    )


@pytest.mark.parametrize(
    "operator,threshold,observed,expected",
    [
        # GREATER_THAN_OR_EQUAL
        (ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.90, 0.90, True),
        (ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.90, 0.9000001, True),
        (ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.90, 0.8999999, False),
        # GREATER_THAN
        (ComparisonOperator.GREATER_THAN, 0.90, 0.9000001, True),
        (ComparisonOperator.GREATER_THAN, 0.90, 0.90, False),
        (ComparisonOperator.GREATER_THAN, 0.90, 0.8999999, False),
        # LESS_THAN_OR_EQUAL
        (ComparisonOperator.LESS_THAN_OR_EQUAL, 0.10, 0.10, True),
        (ComparisonOperator.LESS_THAN_OR_EQUAL, 0.10, 0.0999999, True),
        (ComparisonOperator.LESS_THAN_OR_EQUAL, 0.10, 0.1000001, False),
        # LESS_THAN
        (ComparisonOperator.LESS_THAN, 0.10, 0.0999999, True),
        (ComparisonOperator.LESS_THAN, 0.10, 0.10, False),
        (ComparisonOperator.LESS_THAN, 0.10, 0.1000001, False),
        # EQUAL
        (ComparisonOperator.EQUAL, 0.50, 0.50, True),
        (ComparisonOperator.EQUAL, 0.0, -0.0, True),
        (ComparisonOperator.EQUAL, 0.50, 0.5000001, False),
    ],
)
def test_all_five_comparison_operators_and_boundary_floats(
    operator: ComparisonOperator,
    threshold: float,
    observed: float,
    expected: bool,
) -> None:
    policy = make_policy(
        QualityGateCondition(metric="score", operator=operator, threshold=threshold)
    )
    decision, evaluated = QualityGateEvaluator.evaluate({"score": observed}, policy)
    assert decision is (QualityGateDecision.PASS if expected else QualityGateDecision.FAIL)
    assert len(evaluated) == 1
    assert evaluated[0].metric == "score"
    assert evaluated[0].operator is operator
    assert evaluated[0].threshold == threshold
    assert evaluated[0].observed_value == observed
    assert evaluated[0].passed is expected


def test_combination_rule_all_requires_every_condition_to_pass_and_preserves_order() -> None:
    policy = make_policy(
        QualityGateCondition(
            metric="accuracy", operator=ComparisonOperator.GREATER_THAN_OR_EQUAL, threshold=0.90
        ),
        QualityGateCondition(
            metric="false_positive_rate",
            operator=ComparisonOperator.LESS_THAN_OR_EQUAL,
            threshold=0.05,
        ),
        QualityGateCondition(
            metric="macro_f1", operator=ComparisonOperator.GREATER_THAN, threshold=0.85
        ),
    )

    pass_decision, pass_conds = QualityGateEvaluator().evaluate(
        {"accuracy": 0.92, "false_positive_rate": 0.03, "macro_f1": 0.88, "unused": 1.0},
        policy,
    )
    assert pass_decision is QualityGateDecision.PASS
    assert [c.metric for c in pass_conds] == ["accuracy", "false_positive_rate", "macro_f1"]
    assert all(c.passed for c in pass_conds)

    fail_decision, fail_conds = QualityGateEvaluator.evaluate(
        {"accuracy": 0.92, "false_positive_rate": 0.08, "macro_f1": 0.88},
        policy,
    )
    assert fail_decision is QualityGateDecision.FAIL
    assert [c.passed for c in fail_conds] == [True, False, True]


@pytest.mark.parametrize(
    "metrics,expected_metric",
    [
        ({"accuracy": 0.95}, "recall"),
        ({"accuracy": 0.50}, "recall"),  # Must NOT short-circuit to FAIL when later metric missing!
        ({"accuracy": 0.95, "recall": float("nan")}, "recall"),
        ({"accuracy": 0.95, "recall": float("inf")}, "recall"),
        ({"accuracy": 0.95, "recall": float("-inf")}, "recall"),
        ({"accuracy": 0.95, "recall": True}, "recall"),
        ({"accuracy": 0.95, "recall": "0.95"}, "recall"),
    ],
)
def test_missing_or_non_finite_metric_raises_missing_metric_error_without_short_circuit(
    metrics: dict[str, Any], expected_metric: str
) -> None:
    policy = make_policy(
        QualityGateCondition(
            metric="accuracy", operator=ComparisonOperator.GREATER_THAN_OR_EQUAL, threshold=0.90
        ),
        QualityGateCondition(
            metric="recall", operator=ComparisonOperator.GREATER_THAN_OR_EQUAL, threshold=0.85
        ),
    )
    with pytest.raises(QualityGateMissingMetricError) as exc_info:
        QualityGateEvaluator.evaluate(metrics, policy)
    assert exc_info.value.metric == expected_metric


def test_corrupted_policy_or_metrics_mapping_raises_technical_error() -> None:
    valid_policy = make_policy(
        QualityGateCondition(metric="acc", operator=ComparisonOperator.EQUAL, threshold=1.0)
    )
    with pytest.raises(QualityGateTechnicalError):
        QualityGateEvaluator.evaluate({"acc": 1.0}, "not-a-policy")  # type: ignore[arg-type]

    with pytest.raises(QualityGateTechnicalError):
        QualityGateEvaluator.evaluate(["not-a-mapping"], valid_policy)  # type: ignore[arg-type]

    bypassed_empty = valid_policy.model_copy(update={"conditions": ()})
    with pytest.raises(QualityGateTechnicalError):
        QualityGateEvaluator.evaluate({"acc": 1.0}, bypassed_empty)

    bypassed_rule = valid_policy.model_copy(update={"combination_rule": "ANY"})
    with pytest.raises(QualityGateTechnicalError):
        QualityGateEvaluator.evaluate({"acc": 1.0}, bypassed_rule)
