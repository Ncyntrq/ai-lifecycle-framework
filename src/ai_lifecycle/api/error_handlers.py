"""Centralized exception handlers for FastAPI HTTP error status mapping.

Maps Core and Domain exceptions to exact HTTP status codes:
- 403: AuthorizationError, WorkflowOwnershipError
- 404: Any *NotFoundError
- 409: InvalidWorkflowTransitionError, *ConflictError, Duplicate*Error,
       *NotAllowedError, *AlreadyRecordedError, *AlreadyCreatedError,
       *AlreadyCompletedError, *DisabledError, *NotEligibleError,
       PluginResolutionError, ReviewerMismatchError, etc.
- 422: RequestValidationError, Pydantic ValidationError
- 500: Internal server error / unhandled exceptions

Negative business outcomes (VALIDATION_FAILED, GATE_FAILED, REJECTED)
return HTTP 200/201 with structured JSON bodies and never reach these handlers.
"""

from __future__ import annotations

import json
import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from ai_lifecycle.audit_provenance.errors import (
    AuditEventNotFoundError,
    AuditProvenanceError,
    ProvenanceIntegrityError,
    ProvenanceTargetNotFoundError,
)
from ai_lifecycle.common.authorization import AuthorizationError
from ai_lifecycle.dataset.errors import (
    DatasetError,
    DatasetNotFoundError,
    DatasetVersionNotFoundError,
    PreparedDataArtifactNotFoundError,
    PreprocessingConflictError,
    PreprocessingOperationNotFoundError,
)
from ai_lifecycle.evaluation.errors import (
    DuplicateQualityGatePolicyError,
    DuplicateQualityGateResultError,
    EvaluationConflictError,
    EvaluationError,
    EvaluationInputProvenanceError,
    EvaluationResultNotFoundError,
    EvaluationRunNotFoundError,
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
    QualityGateResultNotFoundError,
    QualityGateTechnicalError,
)
from ai_lifecycle.human_review.errors import (
    DuplicateReviewDecisionError,
    DuplicateReviewTaskError,
    HumanReviewError,
    ReviewDecisionNotFoundError,
    ReviewerMismatchError,
    ReviewTaskAlreadyCompletedError,
    ReviewTaskNotEligibleError,
    ReviewTaskNotFoundError,
)
from ai_lifecycle.plugin_management.errors import (
    DuplicatePluginVersionError,
    InvalidPluginStatusTransitionError,
    PluginManagementError,
    PluginRegistrationNotFoundError,
    PluginResolutionError,
)
from ai_lifecycle.workflow.errors import (
    EvaluationAlreadyRecordedError,
    EvaluationCapacityError,
    EvaluationContextChangedError,
    EvaluationInProgressError,
    EvaluationNotAllowedError,
    PreprocessingAlreadyRecordedError,
    PreprocessingContextChangedError,
    PreprocessingNotAllowedError,
    QualityGateAlreadyRecordedError,
    QualityGateNotAllowedError,
    ReviewDecisionNotAllowedError,
    ReviewTaskAlreadyCreatedError,
    ReviewTaskCreationNotAllowedError,
    ReviewTaskWorkflowMismatchError,
    TrainingAlreadyRecordedError,
    TrainingCapacityError,
    TrainingContextChangedError,
    TrainingInProgressError,
    TrainingNotAllowedError,
    ValidationAlreadyRecordedError,
    ValidationCapacityError,
    ValidationContextChangedError,
    ValidationInProgressError,
    ValidationNotAllowedError,
    ValidationResultNotFoundError,
    WorkflowError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.state import InvalidWorkflowTransitionError

logger = logging.getLogger(__name__)


def _make_error_response(
    status_code: int,
    detail: Any,
    error_code: str,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"detail": detail, "error_code": error_code},
    )


# ---------------------------------------------------------------------------
# Specific Handlers
# ---------------------------------------------------------------------------


async def handle_authorization_error(request: Request, exc: Exception) -> JSONResponse:
    return _make_error_response(
        status.HTTP_403_FORBIDDEN,
        str(exc),
        exc.__class__.__name__,
    )


async def handle_not_found_error(request: Request, exc: Exception) -> JSONResponse:
    return _make_error_response(
        status.HTTP_404_NOT_FOUND,
        str(exc),
        exc.__class__.__name__,
    )


async def handle_conflict_error(request: Request, exc: Exception) -> JSONResponse:
    return _make_error_response(
        status.HTTP_409_CONFLICT,
        str(exc),
        exc.__class__.__name__,
    )


async def handle_validation_error(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, ValidationError):
        try:
            errors = json.loads(exc.json())
        except Exception:
            errors = json.loads(json.dumps(exc.errors(), default=str))
    elif hasattr(exc, "errors"):
        errors = json.loads(json.dumps(exc.errors(), default=str))
    else:
        errors = str(exc)
    return _make_error_response(
        HTTPStatus.UNPROCESSABLE_ENTITY,
        errors,
        exc.__class__.__name__,
    )


async def handle_internal_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", exc)
    return _make_error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "Internal server error",
        "InternalServerError",
    )


# ---------------------------------------------------------------------------
# Registration Helper
# ---------------------------------------------------------------------------


NOT_FOUND_EXCEPTIONS = (
    DatasetNotFoundError,
    DatasetVersionNotFoundError,
    PreparedDataArtifactNotFoundError,
    PreprocessingOperationNotFoundError,
    PluginRegistrationNotFoundError,
    QualityGatePolicyNotFoundError,
    QualityGateResultNotFoundError,
    EvaluationRunNotFoundError,
    EvaluationResultNotFoundError,
    ReviewTaskNotFoundError,
    ReviewDecisionNotFoundError,
    WorkflowNotFoundError,
    ValidationResultNotFoundError,
    ProvenanceTargetNotFoundError,
    AuditEventNotFoundError,
)

CONFLICT_EXCEPTIONS = (
    InvalidWorkflowTransitionError,
    PreprocessingConflictError,
    DuplicatePluginVersionError,
    InvalidPluginStatusTransitionError,
    PluginResolutionError,
    DuplicateQualityGatePolicyError,
    DuplicateQualityGateResultError,
    EvaluationConflictError,
    QualityGatePolicyDisabledError,
    QualityGateTechnicalError,
    EvaluationInputProvenanceError,
    DuplicateReviewTaskError,
    DuplicateReviewDecisionError,
    ReviewTaskAlreadyCompletedError,
    ReviewTaskNotEligibleError,
    ReviewerMismatchError,
    ValidationAlreadyRecordedError,
    ValidationCapacityError,
    ValidationContextChangedError,
    ValidationInProgressError,
    ValidationNotAllowedError,
    PreprocessingAlreadyRecordedError,
    PreprocessingContextChangedError,
    PreprocessingNotAllowedError,
    TrainingAlreadyRecordedError,
    TrainingCapacityError,
    TrainingContextChangedError,
    TrainingInProgressError,
    TrainingNotAllowedError,
    EvaluationAlreadyRecordedError,
    EvaluationCapacityError,
    EvaluationContextChangedError,
    EvaluationInProgressError,
    EvaluationNotAllowedError,
    QualityGateAlreadyRecordedError,
    QualityGateNotAllowedError,
    ReviewTaskCreationNotAllowedError,
    ReviewTaskAlreadyCreatedError,
    ReviewDecisionNotAllowedError,
    ReviewTaskWorkflowMismatchError,
    ProvenanceIntegrityError,
)


def register_error_handlers(app: FastAPI) -> None:
    """Register all centralized exception handlers on the FastAPI app."""
    # 403 Forbidden
    app.add_exception_handler(AuthorizationError, handle_authorization_error)
    app.add_exception_handler(WorkflowOwnershipError, handle_authorization_error)

    # 404 Not Found
    for not_found_cls in NOT_FOUND_EXCEPTIONS:
        app.add_exception_handler(not_found_cls, handle_not_found_error)

    # 409 Conflict
    for conflict_cls in CONFLICT_EXCEPTIONS:
        app.add_exception_handler(conflict_cls, handle_conflict_error)

    # 422 Unprocessable Entity
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(ValidationError, handle_validation_error)

    # Generic domain catch-alls (fallback based on exception class name)
    @app.exception_handler(WorkflowError)
    @app.exception_handler(DatasetError)
    @app.exception_handler(PluginManagementError)
    @app.exception_handler(EvaluationError)
    @app.exception_handler(HumanReviewError)
    @app.exception_handler(AuditProvenanceError)
    async def handle_domain_error(request: Request, exc: Exception) -> JSONResponse:
        name = exc.__class__.__name__
        if "NotFound" in name:
            return await handle_not_found_error(request, exc)
        return await handle_conflict_error(request, exc)

    # 500 Catch-all
    app.add_exception_handler(Exception, handle_internal_error)
