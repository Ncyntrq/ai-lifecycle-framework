"""Pure read stage projection for WorkflowOrchestrator display stage derivation.

This module is intentionally side-effect-free: it never mutates WorkflowState,
never opens database sessions, and derives WorkflowDisplayStage solely from
WorkflowState and the presence/status of child entity snapshots.
"""

from __future__ import annotations

import uuid
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from ai_lifecycle.workflow.state import TERMINAL_STATES, WorkflowState


class WorkflowDisplayStage(StrEnum):
    """Observable stage displayed to operators and monitoring dashboards.

    Maps the internal WorkflowState + child entity progress to a human-readable
    stage without exposing implementation detail of the state machine.
    """

    PRE_EXECUTION = "PRE_EXECUTION"
    VALIDATING = "VALIDATING"
    PREPROCESSING = "PREPROCESSING"
    TRAINING = "TRAINING"
    MODEL_REGISTRATION = "MODEL_REGISTRATION"
    EVALUATING = "EVALUATING"
    QUALITY_GATE = "QUALITY_GATE"
    WAITING_FOR_REVIEW = "WAITING_FOR_REVIEW"
    TERMINAL = "TERMINAL"


class WorkflowStageView(BaseModel):
    """Frozen read DTO for the derived display stage of a Workflow."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        validate_default=True,
        revalidate_instances="always",
    )

    workflow_id: uuid.UUID
    state: WorkflowState
    display_stage: WorkflowDisplayStage


def derive_stage_from_workflow_snapshots(
    *,
    workflow_id: uuid.UUID | None = None,
    state: WorkflowState,
    lifecycle_config: object | None = None,
    validation_result: object | None = None,
    preprocessing_operation: object | None = None,
    prepared_data_artifact: object | None = None,
    training_run: object | None = None,
    model_version: object | None = None,
    evaluation_run: object | None = None,
    evaluation_result: object | None = None,
    quality_gate_result: object | None = None,
) -> WorkflowDisplayStage:
    """Derive the display stage purely from WorkflowState and child entity snapshots.

    This function is a pure projection: it reads state only, never mutates anything,
    and never accesses database sessions. All child entity arguments are optional;
    callers supply whatever they have queried via public ``*QueryService``s.

    The optional ``workflow_id`` and ``quality_gate_result`` keyword arguments are
    retained for backward caller compatibility: while ``state`` remains
    ``IN_PROGRESS`` with a committed ``EvaluationResult``, the workflow stays in
    ``WorkflowDisplayStage.QUALITY_GATE`` until ``ReviewTask`` creation transitions
    ``WorkflowState`` to ``WAITING_FOR_REVIEW`` (or gate failure transitions it to
    ``GATE_FAILED`` / ``FAILED``).

    Stage derivation rules (checked in priority order):

    * ``CREATED``               → ``PRE_EXECUTION``
    * ``WAITING_FOR_REVIEW``    → ``WAITING_FOR_REVIEW``
    * Any terminal state        → ``TERMINAL``
    * ``IN_PROGRESS`` with no ``ValidationResult``
                                → ``VALIDATING``
    * ``IN_PROGRESS`` with a valid ``ValidationResult`` and no ``TrainingRun``:
        - If preprocessing operation is active or not completed
                                → ``PREPROCESSING``
        - If lifecycle config has preprocessing enabled and no prep operation yet
                                → ``PREPROCESSING``
        - Otherwise
                                → ``TRAINING``
    * ``IN_PROGRESS`` with a ``TrainingRun`` present but no ``ModelVersion``:
        - If training run succeeded
                                → ``MODEL_REGISTRATION``
        - Otherwise
                                → ``TRAINING``
    * ``IN_PROGRESS`` with ``ModelVersion`` but no ``EvaluationRun``
                                → ``EVALUATING``
    * ``IN_PROGRESS`` with ``EvaluationRun`` but no ``EvaluationResult``
                                → ``EVALUATING``
    * ``IN_PROGRESS`` with ``EvaluationResult``
                                → ``QUALITY_GATE``
    * Fallback                  → ``TERMINAL``
    """
    if state is WorkflowState.CREATED:
        return WorkflowDisplayStage.PRE_EXECUTION
    if state is WorkflowState.WAITING_FOR_REVIEW:
        return WorkflowDisplayStage.WAITING_FOR_REVIEW
    if state in TERMINAL_STATES:
        return WorkflowDisplayStage.TERMINAL

    # state is IN_PROGRESS from here on.

    # Step 1 — Validation
    if validation_result is None:
        return WorkflowDisplayStage.VALIDATING

    # Step 2 — Preprocessing / Training
    if training_run is None:
        if preprocessing_operation is not None:
            if prepared_data_artifact is None:
                op_status = getattr(preprocessing_operation, "status", None)
                if op_status is not None and str(op_status) == "SUCCEEDED":
                    return WorkflowDisplayStage.TRAINING
                return WorkflowDisplayStage.PREPROCESSING
            return WorkflowDisplayStage.TRAINING

        # Check if lifecycle config indicates preprocessing is enabled
        prep_enabled = getattr(lifecycle_config, "preprocessing_enabled", None)
        if prep_enabled is True:
            return WorkflowDisplayStage.PREPROCESSING

        return WorkflowDisplayStage.TRAINING

    # Step 3 — Training / Model Registration
    if model_version is None:
        training_status = getattr(training_run, "status", None)
        if training_status is not None and str(training_status) == "SUCCEEDED":
            return WorkflowDisplayStage.MODEL_REGISTRATION
        return WorkflowDisplayStage.TRAINING

    # Step 4 — Evaluation
    if evaluation_run is None:
        return WorkflowDisplayStage.EVALUATING

    if evaluation_result is None:
        return WorkflowDisplayStage.EVALUATING

    # Step 5 — Quality Gate
    return WorkflowDisplayStage.QUALITY_GATE


__all__ = [
    "WorkflowDisplayStage",
    "WorkflowStageView",
    "derive_stage_from_workflow_snapshots",
]
