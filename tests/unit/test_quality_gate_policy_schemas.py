import uuid
from datetime import UTC, datetime
from typing import Any, cast

import pytest
from pydantic import ValidationError

from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    QualityGateCondition,
    QualityGatePolicySpec,
)
from ai_lifecycle.evaluation import (
    QualityGatePolicySnapshot,
    QualityGatePolicyStatus,
    RegisterQualityGatePolicyCommand,
)


def policy_payload() -> dict[str, Any]:
    return {
        "policy_key": "demo-default",
        "version": "1.0",
        "conditions": [
            {"metric": "accuracy", "operator": "GREATER_THAN_OR_EQUAL", "threshold": 0.9}
        ],
    }


@pytest.mark.parametrize("field", ["policy_key", "version"])
@pytest.mark.parametrize("value", ["", "  \t\n"])
def test_identity_must_be_non_blank(field: str, value: str) -> None:
    payload = policy_payload()
    payload[field] = value
    with pytest.raises(ValidationError, match=field):
        RegisterQualityGatePolicyCommand.model_validate(payload)


@pytest.mark.parametrize(
    "conditions",
    [
        [],
        None,
        [{"metric": " ", "operator": "EQUAL", "threshold": 1}],
        [{"metric": "accuracy", "operator": "UNKNOWN", "threshold": 1}],
        [{"metric": "accuracy", "operator": "EQUAL", "threshold": "not-a-number"}],
    ],
)
def test_invalid_conditions_are_rejected(conditions: object) -> None:
    payload = policy_payload()
    payload["conditions"] = conditions
    with pytest.raises(ValidationError):
        RegisterQualityGatePolicyCommand.model_validate(payload)


@pytest.mark.parametrize("threshold", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_thresholds_are_rejected(threshold: float) -> None:
    payload = policy_payload()
    payload["conditions"][0]["threshold"] = threshold
    with pytest.raises(ValidationError, match="finite"):
        RegisterQualityGatePolicyCommand.model_validate(payload)


@pytest.mark.parametrize("rule", ["ANY", "AND", "", None])
def test_unsupported_combination_rule_is_rejected(rule: object) -> None:
    payload = policy_payload()
    payload["combination_rule"] = rule
    with pytest.raises(ValidationError, match="combination_rule"):
        RegisterQualityGatePolicyCommand.model_validate(payload)


def test_domain_contract_spec_maps_logical_identity_to_core_key() -> None:
    spec = QualityGatePolicySpec(
        policy_id="demo-default",
        version="1.0",
        conditions=(
            QualityGateCondition(
                metric="accuracy", operator=ComparisonOperator.GREATER_THAN_OR_EQUAL, threshold=0.9
            ),
        ),
    )
    source_id = uuid.uuid4()
    command = RegisterQualityGatePolicyCommand.from_spec(
        spec, source_plugin_registration_id=source_id, metadata={"domain": "demo"}
    )

    assert command.policy_key == spec.policy_id
    assert command.version == spec.version
    assert command.conditions == spec.conditions
    assert command.combination_rule is CombinationRule.ALL
    assert command.source_plugin_registration_id == source_id
    assert command.metadata == {"domain": "demo"}


def test_existing_contract_condition_is_validated_at_core_boundary() -> None:
    condition = QualityGateCondition(metric=" ", operator=ComparisonOperator.EQUAL, threshold=1)
    with pytest.raises(ValidationError, match="metric"):
        RegisterQualityGatePolicyCommand(policy_key="demo", version="1", conditions=(condition,))


def test_command_snapshot_and_conditions_have_frozen_fields() -> None:
    command = RegisterQualityGatePolicyCommand.model_validate(policy_payload())
    snapshot = QualityGatePolicySnapshot(
        **command.model_dump(),
        id=uuid.uuid4(),
        status=QualityGatePolicyStatus.ACTIVE,
        created_at=datetime.now(UTC),
        created_by=uuid.uuid4(),
    )

    for model, field, value in [
        (command, "version", "2.0"),
        (snapshot, "status", QualityGatePolicyStatus.DISABLED),
        (command.conditions[0], "threshold", 0.1),
    ]:
        with pytest.raises(ValidationError, match="frozen"):
            setattr(model, field, value)
    assert isinstance(command.conditions, tuple)


def test_caller_cannot_supply_created_by_or_status() -> None:
    payload = policy_payload()
    payload["created_by"] = uuid.uuid4()
    payload["status"] = "DISABLED"
    with pytest.raises(ValidationError, match="Extra inputs"):
        RegisterQualityGatePolicyCommand.model_validate(payload)


def test_metadata_is_detached_immutable_and_json_serializable() -> None:
    payload = policy_payload()
    payload["metadata"] = {"nested": {"tags": ["original"]}}
    command = RegisterQualityGatePolicyCommand.model_validate(payload)
    payload["metadata"]["nested"]["tags"].append("changed-input")

    assert command.metadata["nested"]["tags"] == ("original",)
    with pytest.raises(TypeError):
        command.metadata["nested"]["tags"][0] = "changed-command"
    serialized = command.model_dump(mode="json")
    assert serialized["metadata"] == {"nested": {"tags": ["original"]}}
    assert RegisterQualityGatePolicyCommand.model_validate(serialized) == command


def test_default_metadata_is_also_immutable() -> None:
    command = RegisterQualityGatePolicyCommand.model_validate(policy_payload())
    with pytest.raises(TypeError):
        cast(dict[str, Any], command.metadata)["key"] = "value"


def test_metadata_must_be_json_data() -> None:
    payload = policy_payload()
    payload["metadata"] = {"value": {"mutable-set"}}
    with pytest.raises(ValidationError, match="metadata"):
        RegisterQualityGatePolicyCommand.model_validate(payload)


@pytest.mark.parametrize("bad_float", [float("nan"), float("inf"), float("-inf")])
def test_metadata_rejects_non_finite_floats(bad_float: float) -> None:
    payload = policy_payload()
    payload["metadata"] = {"nested": [bad_float]}
    with pytest.raises(ValidationError, match="finite"):
        RegisterQualityGatePolicyCommand.model_validate(payload)
