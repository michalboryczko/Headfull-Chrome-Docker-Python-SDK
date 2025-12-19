"""Pytest configuration and fixtures."""

import pytest


@pytest.fixture
def sample_job_response() -> dict:
    """Sample job response from API."""
    return {
        "id": "job-123",
        "status": "completed",
        "queued_at": "2024-01-01T12:00:00Z",
        "started_at": "2024-01-01T12:00:01Z",
        "completed_at": "2024-01-01T12:00:03Z",
        "execution_time_ms": 2000,
        "result": {
            "url": "https://example.com",
            "content": "<html><body>Hello</body></html>",
        },
    }


@pytest.fixture
def sample_session_response() -> dict:
    """Sample session response from API."""
    return {
        "id": "session-456",
        "status": "created",
        "pages": [
            {"url": "https://example.com", "id": "job-123"},
            {"url": "https://example.org", "id": "job-124"},
        ],
    }


@pytest.fixture
def sample_failed_job_response() -> dict:
    """Sample failed job response from API."""
    return {
        "id": "job-fail",
        "status": "failed",
        "queued_at": "2024-01-01T12:00:00Z",
        "started_at": "2024-01-01T12:00:01Z",
        "completed_at": "2024-01-01T12:00:02Z",
        "execution_time_ms": 1000,
        "result": {
            "url": "https://example.com",
            "error": "Connection refused",
        },
    }
