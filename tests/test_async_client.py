"""Tests for async AsyncHeadfullChrome client."""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from headfull_chrome import AsyncHeadfullChrome, SessionConfig
from headfull_chrome.exceptions import APIError, JobNotFoundError


@pytest.fixture
def async_client() -> AsyncHeadfullChrome:
    """Create an async client for testing."""
    return AsyncHeadfullChrome()


class TestAsyncHeadfullChromeInit:
    """Tests for async client initialization."""

    def test_default_values(self) -> None:
        client = AsyncHeadfullChrome()
        assert client.base_url == "http://localhost:8000"
        assert client.timeout == 30.0

    def test_custom_values(self) -> None:
        client = AsyncHeadfullChrome(
            base_url="http://api.example.com",
            timeout=60.0,
        )
        assert client.base_url == "http://api.example.com"
        assert client.timeout == 60.0

    def test_trailing_slash_removed(self) -> None:
        client = AsyncHeadfullChrome(base_url="http://localhost:8000/")
        assert client.base_url == "http://localhost:8000"


class TestAsyncContextManager:
    """Tests for async context manager behavior."""

    @pytest.mark.asyncio
    async def test_aenter_creates_client(self) -> None:
        async with AsyncHeadfullChrome() as client:
            assert client._client is not None
            assert isinstance(client._client, httpx.AsyncClient)

    @pytest.mark.asyncio
    async def test_aexit_closes_client(self) -> None:
        hc = AsyncHeadfullChrome()
        async with hc:
            pass
        assert hc._client is None


class TestAsyncHealthCheck:
    """Tests for async health_check method."""

    @pytest.mark.asyncio
    async def test_healthy(self) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 200

            with patch.object(
                client._client, "get", new_callable=AsyncMock, return_value=mock_response
            ):
                assert await client.health_check() is True

    @pytest.mark.asyncio
    async def test_unhealthy(self) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 500

            with patch.object(
                client._client, "get", new_callable=AsyncMock, return_value=mock_response
            ):
                assert await client.health_check() is False

    @pytest.mark.asyncio
    async def test_connection_error(self) -> None:
        async with AsyncHeadfullChrome() as client:
            with patch.object(
                client._client,
                "get",
                new_callable=AsyncMock,
                side_effect=httpx.RequestError("Connection refused"),
            ):
                assert await client.health_check() is False


class TestAsyncGetJob:
    """Tests for async get_job method."""

    @pytest.mark.asyncio
    async def test_get_job_success(self, sample_job_response: dict) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = sample_job_response

            with patch.object(
                client._client, "get", new_callable=AsyncMock, return_value=mock_response
            ):
                job = await client.get_job("job-123")
                assert job.id == "job-123"
                assert job.is_success is True

    @pytest.mark.asyncio
    async def test_get_job_not_found(self) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 404

            with patch.object(
                client._client, "get", new_callable=AsyncMock, return_value=mock_response
            ):
                with pytest.raises(JobNotFoundError) as exc_info:
                    await client.get_job("nonexistent")
                assert exc_info.value.job_id == "nonexistent"

    @pytest.mark.asyncio
    async def test_get_job_api_error(self) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"

            with patch.object(
                client._client, "get", new_callable=AsyncMock, return_value=mock_response
            ):
                with pytest.raises(APIError) as exc_info:
                    await client.get_job("job-123")
                assert exc_info.value.status_code == 500


class TestAsyncCreateSession:
    """Tests for async create_session method."""

    @pytest.mark.asyncio
    async def test_create_session_success(self, sample_session_response: dict) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = [sample_session_response]

            with patch.object(
                client._client, "post", new_callable=AsyncMock, return_value=mock_response
            ):
                session = await client.create_session(
                    ["https://example.com", "https://example.org"]
                )
                assert session.id == "session-456"
                assert len(session.pages) == 2

    @pytest.mark.asyncio
    async def test_create_session_with_config(self, sample_session_response: dict) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = [sample_session_response]

            with patch.object(
                client._client, "post", new_callable=AsyncMock, return_value=mock_response
            ) as mock_post:
                config = SessionConfig(delay_between_requests=5)
                await client.create_session(["https://example.com"], config=config)

                call_args = mock_post.call_args
                payload = call_args.kwargs["json"]
                assert payload[0]["config"]["delay_between_requests"] == 5

    @pytest.mark.asyncio
    async def test_create_session_api_error(self) -> None:
        async with AsyncHeadfullChrome() as client:
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.text = "Invalid request"

            with patch.object(
                client._client, "post", new_callable=AsyncMock, return_value=mock_response
            ):
                with pytest.raises(APIError) as exc_info:
                    await client.create_session(["invalid-url"])
                assert exc_info.value.status_code == 400
