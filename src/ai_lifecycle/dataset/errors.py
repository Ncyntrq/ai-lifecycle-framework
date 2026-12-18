import uuid


class DatasetError(Exception):
    """Base error for the Dataset module."""


class DatasetNotFoundError(DatasetError):
    def __init__(self, dataset_id: uuid.UUID) -> None:
        super().__init__(f"Dataset not found: {dataset_id}")


class DatasetVersionNotFoundError(DatasetError):
    def __init__(self, dataset_version_id: uuid.UUID) -> None:
        super().__init__(f"DatasetVersion not found: {dataset_version_id}")


class PreprocessingOperationNotFoundError(DatasetError):
    def __init__(self, operation_id: uuid.UUID) -> None:
        super().__init__(f"PreprocessingOperation not found: {operation_id}")


class PreparedDataArtifactNotFoundError(DatasetError):
    def __init__(self, artifact_id: uuid.UUID) -> None:
        super().__init__(f"PreparedDataArtifact not found: {artifact_id}")


class PreprocessingConflictError(DatasetError):
    """A trusted preparation command conflicts with existing lifecycle evidence."""


class DatasetUploadError(DatasetError):
    """Invalid, unsafe, or malformed dataset archive upload."""


class DatasetUploadTooLargeError(DatasetUploadError):
    """Uploaded dataset archive exceeds configured byte limits."""
