"""Domain errors for the Model Lifecycle module."""

import uuid


class ModelLifecycleError(Exception):
    """Base error for the Model Lifecycle module."""


class TrainingRunNotFoundError(ModelLifecycleError):
    def __init__(self, training_run_id: uuid.UUID) -> None:
        self.training_run_id = training_run_id
        super().__init__(f"TrainingRun not found: {training_run_id}")


class ModelVersionNotFoundError(ModelLifecycleError):
    def __init__(self, model_version_id: uuid.UUID) -> None:
        self.model_version_id = model_version_id
        super().__init__(f"ModelVersion not found: {model_version_id}")


class TrainingConflictError(ModelLifecycleError):
    """TrainingRun creation or state transition conflicts with persisted evidence."""


class TrainingInputProvenanceError(ModelLifecycleError):
    """TrainingRun effective input provenance is missing, incomplete, or mismatched."""


class ModelRegistrationNotEligibleError(ModelLifecycleError):
    """ModelVersion registration requires a SUCCEEDED TrainingRun and matching artifact ref."""


class DuplicateModelVersionError(ModelLifecycleError):
    def __init__(self, training_run_id: uuid.UUID | str) -> None:
        self.training_run_id = training_run_id
        if isinstance(training_run_id, uuid.UUID):
            super().__init__(f"ModelVersion already registered for TrainingRun: {training_run_id}")
        else:
            super().__init__(training_run_id)
