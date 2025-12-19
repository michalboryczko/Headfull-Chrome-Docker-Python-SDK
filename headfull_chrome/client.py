"""Headfull Chrome API clients (sync and async)."""

from __future__ import annotations

import asyncio
import time

import httpx

from headfull_chrome.exceptions import (
    APIError,
    JobFailedError,
    JobNotFoundError,
    JobTimeoutError,
)
from headfull_chrome.models import (
    ContentResult,
    Job,
    JobStatus,
    Session,
    SessionConfig,
)


class AsyncHeadfullChrome:
    """Async client for Headfull Chrome API."""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        timeout: float = 30.0,
    ) -> None:
        """
        Initialize the async client.

        Args:
            base_url: API base URL
            timeout: Default HTTP timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> AsyncHeadfullChrome:
        """Enter async context."""
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        return self

    async def __aexit__(self, *args: object) -> None:
        """Exit async context."""
        if self._client:
            await self._client.aclose()
            self._client = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Get HTTP client, creating if needed."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def health_check(self) -> bool:
        """Check if the API is healthy."""
        try:
            response = await self.client.get("/health")
            return response.status_code == 200
        except httpx.RequestError:
            return False

    async def create_sessions(
        self,
        requests: list[tuple[list[str], SessionConfig | None]],
    ) -> list[Session]:
        """
        Create multiple browser sessions.

        Args:
            requests: List of (urls, config) tuples

        Returns:
            List of created sessions
        """
        payload: list[dict[str, object]] = []
        for urls, config in requests:
            item: dict[str, object] = {"pages": urls}
            if config:
                item["config"] = config.to_dict()
            payload.append(item)

        response = await self.client.post("/contents", json=payload)

        if response.status_code != 201:
            raise APIError(response.status_code, response.text)

        return [Session.from_api_response(s) for s in response.json()]

    async def create_session(
        self,
        urls: list[str],
        config: SessionConfig | None = None,
    ) -> Session:
        """
        Create a single browser session.

        Args:
            urls: URLs to fetch
            config: Optional session configuration

        Returns:
            Created session
        """
        sessions = await self.create_sessions([(urls, config)])
        return sessions[0]

    async def get_job(self, job_id: str) -> Job:
        """
        Get job status and result.

        Args:
            job_id: Job ID to look up

        Returns:
            Job details

        Raises:
            JobNotFoundError: If job doesn't exist
        """
        response = await self.client.get(f"/jobs/{job_id}")

        if response.status_code == 404:
            raise JobNotFoundError(job_id)

        if response.status_code != 200:
            raise APIError(response.status_code, response.text)

        return Job.from_api_response(response.json())

    async def wait_for_job(
        self,
        job_id: str,
        timeout: float = 60.0,
        poll_interval: float = 1.0,
        raise_on_failure: bool = True,
    ) -> Job:
        """
        Wait for a job to complete.

        Args:
            job_id: Job ID to wait for
            timeout: Maximum wait time in seconds
            poll_interval: Time between status checks
            raise_on_failure: Raise JobFailedError if job fails

        Returns:
            Completed job

        Raises:
            JobTimeoutError: If timeout exceeded
            JobFailedError: If job failed and raise_on_failure is True
        """
        start = time.monotonic()

        while time.monotonic() - start < timeout:
            job = await self.get_job(job_id)

            if job.is_complete:
                if raise_on_failure and job.status == JobStatus.FAILED:
                    error = (job.result.error if job.result else None) or "Unknown error"
                    raise JobFailedError(job_id, error)
                return job

            await asyncio.sleep(poll_interval)

        raise JobTimeoutError(job_id, timeout)

    async def wait_for_jobs(
        self,
        job_ids: list[str],
        timeout: float = 120.0,
        poll_interval: float = 1.0,
    ) -> list[Job]:
        """
        Wait for multiple jobs to complete.

        Args:
            job_ids: Job IDs to wait for
            timeout: Maximum wait time in seconds
            poll_interval: Time between status checks

        Returns:
            List of completed jobs
        """
        tasks = [
            self.wait_for_job(
                job_id,
                timeout=timeout,
                poll_interval=poll_interval,
                raise_on_failure=False,
            )
            for job_id in job_ids
        ]
        return await asyncio.gather(*tasks)

    async def fetch_content(
        self,
        url: str,
        config: SessionConfig | None = None,
        timeout: float = 60.0,
    ) -> ContentResult:
        """
        Fetch content from a single URL (convenience method).

        Args:
            url: URL to fetch
            config: Optional session configuration
            timeout: Maximum wait time

        Returns:
            Content result
        """
        session = await self.create_session([url], config)
        job = await self.wait_for_job(
            session.pages[0].job_id,
            timeout=timeout,
            raise_on_failure=False,
        )
        return job.result or ContentResult(url=url, error="No result")

    async def fetch_contents(
        self,
        urls: list[str],
        config: SessionConfig | None = None,
        timeout: float = 120.0,
    ) -> list[ContentResult]:
        """
        Fetch content from multiple URLs in a single session.

        Args:
            urls: URLs to fetch
            config: Optional session configuration
            timeout: Maximum wait time

        Returns:
            List of content results (in same order as URLs)
        """
        session = await self.create_session(urls, config)
        jobs = await self.wait_for_jobs(
            session.job_ids,
            timeout=timeout,
        )

        # Map results back to URL order
        job_map = {j.id: j for j in jobs}
        results = []
        for page in session.pages:
            job = job_map.get(page.job_id)
            if job and job.result:
                results.append(job.result)
            else:
                results.append(ContentResult(url=page.url, error="No result"))

        return results

    async def fetch_parallel(
        self,
        urls: list[str],
        config: SessionConfig | None = None,
        timeout: float = 120.0,
    ) -> list[ContentResult]:
        """
        Fetch multiple URLs in parallel (separate sessions).

        Use this when URLs are independent and you want maximum speed.

        Args:
            urls: URLs to fetch
            config: Optional session configuration (applied to all)
            timeout: Maximum wait time

        Returns:
            List of content results
        """
        requests = [([url], config) for url in urls]
        sessions = await self.create_sessions(requests)

        all_job_ids = [s.pages[0].job_id for s in sessions]
        jobs = await self.wait_for_jobs(all_job_ids, timeout=timeout)

        return [
            j.result or ContentResult(url=urls[i], error="No result") for i, j in enumerate(jobs)
        ]


class HeadfullChrome:
    """Synchronous client for Headfull Chrome API."""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        timeout: float = 30.0,
    ) -> None:
        """
        Initialize the sync client.

        Args:
            base_url: API base URL
            timeout: Default HTTP timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: httpx.Client | None = None

    def __enter__(self) -> HeadfullChrome:
        """Enter context."""
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
        )
        return self

    def __exit__(self, *args: object) -> None:
        """Exit context."""
        if self._client:
            self._client.close()
            self._client = None

    @property
    def client(self) -> httpx.Client:
        """Get HTTP client, creating if needed."""
        if self._client is None:
            self._client = httpx.Client(
                base_url=self.base_url,
                timeout=self.timeout,
            )
        return self._client

    def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            self._client.close()
            self._client = None

    def health_check(self) -> bool:
        """Check if the API is healthy."""
        try:
            response = self.client.get("/health")
            return response.status_code == 200
        except httpx.RequestError:
            return False

    def create_sessions(
        self,
        requests: list[tuple[list[str], SessionConfig | None]],
    ) -> list[Session]:
        """
        Create multiple browser sessions.

        Args:
            requests: List of (urls, config) tuples

        Returns:
            List of created sessions
        """
        payload: list[dict[str, object]] = []
        for urls, config in requests:
            item: dict[str, object] = {"pages": urls}
            if config:
                item["config"] = config.to_dict()
            payload.append(item)

        response = self.client.post("/contents", json=payload)

        if response.status_code != 201:
            raise APIError(response.status_code, response.text)

        return [Session.from_api_response(s) for s in response.json()]

    def create_session(
        self,
        urls: list[str],
        config: SessionConfig | None = None,
    ) -> Session:
        """
        Create a single browser session.

        Args:
            urls: URLs to fetch
            config: Optional session configuration

        Returns:
            Created session
        """
        sessions = self.create_sessions([(urls, config)])
        return sessions[0]

    def get_job(self, job_id: str) -> Job:
        """
        Get job status and result.

        Args:
            job_id: Job ID to look up

        Returns:
            Job details

        Raises:
            JobNotFoundError: If job doesn't exist
        """
        response = self.client.get(f"/jobs/{job_id}")

        if response.status_code == 404:
            raise JobNotFoundError(job_id)

        if response.status_code != 200:
            raise APIError(response.status_code, response.text)

        return Job.from_api_response(response.json())

    def wait_for_job(
        self,
        job_id: str,
        timeout: float = 60.0,
        poll_interval: float = 1.0,
        raise_on_failure: bool = True,
    ) -> Job:
        """
        Wait for a job to complete.

        Args:
            job_id: Job ID to wait for
            timeout: Maximum wait time in seconds
            poll_interval: Time between status checks
            raise_on_failure: Raise JobFailedError if job fails

        Returns:
            Completed job

        Raises:
            JobTimeoutError: If timeout exceeded
            JobFailedError: If job failed and raise_on_failure is True
        """
        start = time.monotonic()

        while time.monotonic() - start < timeout:
            job = self.get_job(job_id)

            if job.is_complete:
                if raise_on_failure and job.status == JobStatus.FAILED:
                    error = (job.result.error if job.result else None) or "Unknown error"
                    raise JobFailedError(job_id, error)
                return job

            time.sleep(poll_interval)

        raise JobTimeoutError(job_id, timeout)

    def wait_for_jobs(
        self,
        job_ids: list[str],
        timeout: float = 120.0,
        poll_interval: float = 1.0,
    ) -> list[Job]:
        """
        Wait for multiple jobs to complete.

        Args:
            job_ids: Job IDs to wait for
            timeout: Maximum wait time in seconds
            poll_interval: Time between status checks

        Returns:
            List of completed jobs
        """
        return [
            self.wait_for_job(
                job_id,
                timeout=timeout,
                poll_interval=poll_interval,
                raise_on_failure=False,
            )
            for job_id in job_ids
        ]

    def fetch_content(
        self,
        url: str,
        config: SessionConfig | None = None,
        timeout: float = 60.0,
    ) -> ContentResult:
        """
        Fetch content from a single URL (convenience method).

        Args:
            url: URL to fetch
            config: Optional session configuration
            timeout: Maximum wait time

        Returns:
            Content result
        """
        session = self.create_session([url], config)
        job = self.wait_for_job(
            session.pages[0].job_id,
            timeout=timeout,
            raise_on_failure=False,
        )
        return job.result or ContentResult(url=url, error="No result")

    def fetch_contents(
        self,
        urls: list[str],
        config: SessionConfig | None = None,
        timeout: float = 120.0,
    ) -> list[ContentResult]:
        """
        Fetch content from multiple URLs in a single session.

        Args:
            urls: URLs to fetch
            config: Optional session configuration
            timeout: Maximum wait time

        Returns:
            List of content results (in same order as URLs)
        """
        session = self.create_session(urls, config)
        jobs = self.wait_for_jobs(
            session.job_ids,
            timeout=timeout,
        )

        # Map results back to URL order
        job_map = {j.id: j for j in jobs}
        results = []
        for page in session.pages:
            job = job_map.get(page.job_id)
            if job and job.result:
                results.append(job.result)
            else:
                results.append(ContentResult(url=page.url, error="No result"))

        return results

    def fetch_parallel(
        self,
        urls: list[str],
        config: SessionConfig | None = None,
        timeout: float = 120.0,
    ) -> list[ContentResult]:
        """
        Fetch multiple URLs in parallel (separate sessions).

        Note: In sync mode, jobs are created in parallel but
        waited on sequentially. Use async client for true parallelism.

        Args:
            urls: URLs to fetch
            config: Optional session configuration (applied to all)
            timeout: Maximum wait time

        Returns:
            List of content results
        """
        requests = [([url], config) for url in urls]
        sessions = self.create_sessions(requests)

        all_job_ids = [s.pages[0].job_id for s in sessions]
        jobs = self.wait_for_jobs(all_job_ids, timeout=timeout)

        return [
            j.result or ContentResult(url=urls[i], error="No result") for i, j in enumerate(jobs)
        ]
