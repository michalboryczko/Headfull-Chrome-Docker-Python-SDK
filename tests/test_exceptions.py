"""Tests for SDK exceptions."""

from headfull_chrome.exceptions import (
    APIError,
    HeadfullChromeError,
    JobFailedError,
    JobNotFoundError,
    JobTimeoutError,
)


class TestHeadfullChromeError:
    """Tests for base exception."""

    def test_is_exception(self) -> None:
        error = HeadfullChromeError("Something went wrong")
        assert isinstance(error, Exception)
        assert str(error) == "Something went wrong"


class TestAPIError:
    """Tests for APIError."""

    def test_attributes(self) -> None:
        error = APIError(500, "Internal Server Error")
        assert error.status_code == 500
        assert error.message == "Internal Server Error"
        assert "500" in str(error)
        assert "Internal Server Error" in str(error)

    def test_inheritance(self) -> None:
        error = APIError(400, "Bad Request")
        assert isinstance(error, HeadfullChromeError)


class TestJobNotFoundError:
    """Tests for JobNotFoundError."""

    def test_attributes(self) -> None:
        error = JobNotFoundError("job-123")
        assert error.job_id == "job-123"
        assert "job-123" in str(error)

    def test_inheritance(self) -> None:
        error = JobNotFoundError("job-123")
        assert isinstance(error, HeadfullChromeError)


class TestJobTimeoutError:
    """Tests for JobTimeoutError."""

    def test_attributes(self) -> None:
        error = JobTimeoutError("job-123", 60.0)
        assert error.job_id == "job-123"
        assert error.timeout == 60.0
        assert "job-123" in str(error)
        assert "60" in str(error)

    def test_inheritance(self) -> None:
        error = JobTimeoutError("job-123", 30.0)
        assert isinstance(error, HeadfullChromeError)


class TestJobFailedError:
    """Tests for JobFailedError."""

    def test_attributes(self) -> None:
        error = JobFailedError("job-123", "Connection refused")
        assert error.job_id == "job-123"
        assert error.error == "Connection refused"
        assert "job-123" in str(error)
        assert "Connection refused" in str(error)

    def test_inheritance(self) -> None:
        error = JobFailedError("job-123", "Error")
        assert isinstance(error, HeadfullChromeError)
