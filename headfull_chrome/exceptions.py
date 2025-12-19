"""SDK exceptions."""


class HeadfullChromeError(Exception):
    """Base exception for all SDK errors."""

    pass


class APIError(HeadfullChromeError):
    """Error returned from the API."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"API error ({status_code}): {message}")


class JobNotFoundError(HeadfullChromeError):
    """Job with the given ID was not found."""

    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"Job not found: {job_id}")


class JobTimeoutError(HeadfullChromeError):
    """Job did not complete within the timeout period."""

    def __init__(self, job_id: str, timeout: float) -> None:
        self.job_id = job_id
        self.timeout = timeout
        super().__init__(f"Job {job_id} did not complete within {timeout}s")


class JobFailedError(HeadfullChromeError):
    """Job failed during processing."""

    def __init__(self, job_id: str, error: str) -> None:
        self.job_id = job_id
        self.error = error
        super().__init__(f"Job {job_id} failed: {error}")
