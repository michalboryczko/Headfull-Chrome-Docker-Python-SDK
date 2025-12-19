"""Tests for sync HeadfullChrome client."""

from unittest.mock import MagicMock, patch

import httpx
import pytest

from headfull_chrome import HeadfullChrome, SessionConfig
from headfull_chrome.exceptions import APIError, JobNotFoundError


class TestHeadfullChromeInit:
    """Tests for client initialization."""

    def test_default_values(self) -> None:
        client = HeadfullChrome()
        assert client.base_url == "http://localhost:8000"
        assert client.timeout == 30.0

    def test_custom_values(self) -> None:
        client = HeadfullChrome(
            base_url="http://api.example.com",
            timeout=60.0,
        )
        assert client.base_url == "http://api.example.com"
        assert client.timeout == 60.0

    def test_trailing_slash_removed(self) -> None:
        client = HeadfullChrome(base_url="http://localhost:8000/")
        assert client.base_url == "http://localhost:8000"


class TestHeadfullChromeContextManager:
    """Tests for context manager behavior."""

    def test_enter_creates_client(self) -> None:
        with HeadfullChrome() as client:
            assert client._client is not None
            assert isinstance(client._client, httpx.Client)

    def test_exit_closes_client(self) -> None:
        hc = HeadfullChrome()
        with hc:
            pass
        assert hc._client is None


class TestHealthCheck:
    """Tests for health_check method."""

    def test_healthy(self) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 200

            with patch.object(client._client, "get", return_value=mock_response):
                assert client.health_check() is True

    def test_unhealthy(self) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 500

            with patch.object(client._client, "get", return_value=mock_response):
                assert client.health_check() is False

    def test_connection_error(self) -> None:
        with (
            HeadfullChrome() as client,
            patch.object(
                client._client,
                "get",
                side_effect=httpx.RequestError("Connection refused"),
            ),
        ):
            assert client.health_check() is False


class TestGetJob:
    """Tests for get_job method."""

    def test_get_job_success(self, sample_job_response: dict) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = sample_job_response

            with patch.object(client._client, "get", return_value=mock_response):
                job = client.get_job("job-123")
                assert job.id == "job-123"
                assert job.is_success is True

    def test_get_job_not_found(self) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 404

            with patch.object(client._client, "get", return_value=mock_response):
                with pytest.raises(JobNotFoundError) as exc_info:
                    client.get_job("nonexistent")
                assert exc_info.value.job_id == "nonexistent"

    def test_get_job_api_error(self) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"

            with patch.object(client._client, "get", return_value=mock_response):
                with pytest.raises(APIError) as exc_info:
                    client.get_job("job-123")
                assert exc_info.value.status_code == 500


class TestCreateSession:
    """Tests for create_session method."""

    def test_create_session_success(self, sample_session_response: dict) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = [sample_session_response]

            with patch.object(client._client, "post", return_value=mock_response):
                session = client.create_session(["https://example.com", "https://example.org"])
                assert session.id == "session-456"
                assert len(session.pages) == 2

    def test_create_session_with_config(self, sample_session_response: dict) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = [sample_session_response]

            with patch.object(client._client, "post", return_value=mock_response) as mock_post:
                config = SessionConfig(delay_between_requests=5)
                client.create_session(["https://example.com"], config=config)

                call_args = mock_post.call_args
                payload = call_args.kwargs["json"]
                assert payload[0]["config"]["delay_between_requests"] == 5

    def test_create_session_api_error(self) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.text = "Invalid request"

            with patch.object(client._client, "post", return_value=mock_response):
                with pytest.raises(APIError) as exc_info:
                    client.create_session(["invalid-url"])
                assert exc_info.value.status_code == 400


class TestCreateSessions:
    """Tests for create_sessions method."""

    def test_create_multiple_sessions(self, sample_session_response: dict) -> None:
        with HeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = [
                sample_session_response,
                sample_session_response,
            ]

            with patch.object(client._client, "post", return_value=mock_response):
                sessions = client.create_sessions(
                    [
                        (["https://example.com"], None),
                        (["https://example.org"], SessionConfig(delay_between_requests=2)),
                    ]
                )
                assert len(sessions) == 2
