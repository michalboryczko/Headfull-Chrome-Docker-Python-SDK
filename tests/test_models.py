"""Tests for SDK models."""

from datetime import datetime, timezone

from headfull_chrome.models import (
    ContentResult,
    Job,
    JobStatus,
    PageJob,
    Session,
    SessionConfig,
)


class TestJobStatus:
    """Tests for JobStatus enum."""

    def test_values(self) -> None:
        assert JobStatus.QUEUED.value == "queued"
        assert JobStatus.IN_PROGRESS.value == "in_progress"
        assert JobStatus.COMPLETED.value == "completed"
        assert JobStatus.FAILED.value == "failed"

    def test_from_string(self) -> None:
        assert JobStatus("queued") == JobStatus.QUEUED
        assert JobStatus("completed") == JobStatus.COMPLETED


class TestSessionConfig:
    """Tests for SessionConfig."""

    def test_defaults(self) -> None:
        config = SessionConfig()
        assert config.delay_between_requests == 0
        assert config.proxy_server is None

    def test_custom_values(self) -> None:
        config = SessionConfig(
            delay_between_requests=5,
            proxy_server="http://proxy:8080",
        )
        assert config.delay_between_requests == 5
        assert config.proxy_server == "http://proxy:8080"

    def test_to_dict(self) -> None:
        config = SessionConfig(
            delay_between_requests=3,
            proxy_server="http://proxy:8080",
        )
        result = config.to_dict()
        assert result == {
            "delay_between_requests": 3,
            "proxy_server": "http://proxy:8080",
        }

    def test_to_dict_no_proxy(self) -> None:
        config = SessionConfig(delay_between_requests=2)
        result = config.to_dict()
        assert result["delay_between_requests"] == 2
        assert result["proxy_server"] is None


class TestContentResult:
    """Tests for ContentResult."""

    def test_success(self) -> None:
        result = ContentResult(
            url="https://example.com",
            content="<html></html>",
        )
        assert result.success is True
        assert result.url == "https://example.com"
        assert result.content == "<html></html>"
        assert result.error is None

    def test_failure(self) -> None:
        result = ContentResult(
            url="https://example.com",
            error="Connection refused",
        )
        assert result.success is False
        assert result.error == "Connection refused"
        assert result.content is None

    def test_metadata(self) -> None:
        result = ContentResult(
            url="https://example.com",
            content="<html></html>",
            metadata={"status_code": 200},
        )
        assert result.metadata == {"status_code": 200}


class TestJob:
    """Tests for Job model."""

    def test_from_api_response(self, sample_job_response: dict) -> None:
        job = Job.from_api_response(sample_job_response)

        assert job.id == "job-123"
        assert job.url == "https://example.com"
        assert job.status == JobStatus.COMPLETED
        assert job.is_complete is True
        assert job.is_success is True
        assert job.result is not None
        assert job.result.content == "<html><body>Hello</body></html>"

    def test_from_api_response_failed(self, sample_failed_job_response: dict) -> None:
        job = Job.from_api_response(sample_failed_job_response)

        assert job.id == "job-fail"
        assert job.status == JobStatus.FAILED
        assert job.is_complete is True
        assert job.is_success is False
        assert job.result is not None
        assert job.result.error == "Connection refused"

    def test_is_complete_queued(self) -> None:
        job = Job(
            id="job-1",
            url="https://example.com",
            status=JobStatus.QUEUED,
            queued_at=datetime.now(timezone.utc),
        )
        assert job.is_complete is False

    def test_is_complete_in_progress(self) -> None:
        job = Job(
            id="job-1",
            url="https://example.com",
            status=JobStatus.IN_PROGRESS,
            queued_at=datetime.now(timezone.utc),
        )
        assert job.is_complete is False


class TestSession:
    """Tests for Session model."""

    def test_from_api_response(self, sample_session_response: dict) -> None:
        session = Session.from_api_response(sample_session_response)

        assert session.id == "session-456"
        assert session.status == "created"
        assert len(session.pages) == 2
        assert session.pages[0].url == "https://example.com"
        assert session.pages[0].job_id == "job-123"

    def test_job_ids(self, sample_session_response: dict) -> None:
        session = Session.from_api_response(sample_session_response)
        assert session.job_ids == ["job-123", "job-124"]


class TestPageJob:
    """Tests for PageJob model."""

    def test_creation(self) -> None:
        page = PageJob(url="https://example.com", job_id="job-123")
        assert page.url == "https://example.com"
        assert page.job_id == "job-123"
