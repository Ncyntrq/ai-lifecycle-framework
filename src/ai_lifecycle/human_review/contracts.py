"""Pure Human Review enums and failure diagnostics; zero ORM or Workflow imports."""

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, StrictStr, model_validator


class _HumanReviewContractDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )


class ReviewTaskStatus(StrEnum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"


class ReviewDecisionType(StrEnum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"


class ReviewTaskFailureCode(StrEnum):
    GATE_RESULT_UNAVAILABLE = "REVIEW_TASK_GATE_RESULT_UNAVAILABLE"
    GATE_NOT_PASSED = "REVIEW_TASK_GATE_NOT_PASSED"
    CONTEXT_INVALID = "REVIEW_TASK_CONTEXT_INVALID"
    CREATION_FAILED = "REVIEW_TASK_CREATION_FAILED"


_REVIEW_TASK_SAFE_MESSAGES: dict[ReviewTaskFailureCode, str] = {
    ReviewTaskFailureCode.GATE_RESULT_UNAVAILABLE: (
        "QualityGateResult evidence is unavailable for review task creation."
    ),
    ReviewTaskFailureCode.GATE_NOT_PASSED: (
        "QualityGateResult did not pass and cannot create a review task."
    ),
    ReviewTaskFailureCode.CONTEXT_INVALID: "Review task creation context is invalid.",
    ReviewTaskFailureCode.CREATION_FAILED: "Review task creation failed.",
}


class ReviewTaskErrorInfo(_HumanReviewContractDTO):
    """Persistable ReviewTask creation diagnostics contain only a code and fixed safe message."""

    code: ReviewTaskFailureCode
    message: StrictStr

    @classmethod
    def for_code(cls, code: ReviewTaskFailureCode) -> Self:
        return cls(code=code, message=_REVIEW_TASK_SAFE_MESSAGES[code])

    @model_validator(mode="after")
    def require_safe_message(self) -> Self:
        if self.message != _REVIEW_TASK_SAFE_MESSAGES[self.code]:
            raise ValueError("ReviewTask diagnostics require the fixed safe message")
        return self


__all__ = [
    "ReviewDecisionType",
    "ReviewTaskErrorInfo",
    "ReviewTaskFailureCode",
    "ReviewTaskStatus",
]
