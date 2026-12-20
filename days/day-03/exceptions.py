class PipelineError(Exception):
    """Base exception for the Day 3 data pipeline."""


class ApiFetchError(PipelineError):
    """Raised when the remote JSON API cannot be reached or returns an error status."""


class DataValidationError(PipelineError):
    """Raised when the JSON response structure is invalid or empty."""


class FileExportError(PipelineError):
    """Raised when writing JSON or CSV output to disk fails."""
