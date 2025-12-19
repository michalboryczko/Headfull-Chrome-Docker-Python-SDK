"""SDK data models."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class JobStatus(str, Enum):
    """Job processing status."""

    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class SessionConfig:
    """Configuration for a browser session."""

    delay_between_requests: int = 0
    """Seconds to wait between page loads."""

    proxy_server: str | None = None
    """Proxy server URL (e.g., 'http://proxy:8080')."""

    def to_dict(self) -> dict[str, Any]:
        """Convert to API request format."""
        return {
            "delay_between_requests": self.delay_between_requests,
            "proxy_server": self.proxy_server,
        }


@dataclass
class ContentResult:
    """Result of fetching a page's content."""

    url: str
    """The URL that was fetched."""

    content: str | None = None
    """HTML content of the page (if successful)."""

    error: str | None = None
    """Error message (if failed)."""

    metadata: dict[str, Any] = field(default_factory=dict)
    """Additional metadata about the fetch."""

    @property
    def success(self) -> bool:
        """Whether the fetch was successful."""
        return self.error is None and self.content is not None


@dataclass
class Job:
    """Represents a content fetch job."""

    id: str
    """Unique job identifier."""

    url: str
    """URL being fetched."""

    status: JobStatus
    """Current job status."""

    queued_at: datetime
    """When the job was queued."""

    started_at: datetime | None = None
    """When processing started."""

    completed_at: datetime | None = None
    """When processing completed."""

    execution_time_ms: int | None = None
    """Processing time in milliseconds."""

    result: ContentResult | None = None
    """Fetch result (when completed)."""

    @property
    def is_complete(self) -> bool:
        """Whether the job has finished (success or failure)."""
        return self.status in (JobStatus.COMPLETED, JobStatus.FAILED)

    @property
    def is_success(self) -> bool:
        """Whether the job completed successfully."""
        return self.status == JobStatus.COMPLETED

    @classmethod
    def from_api_response(cls, data: dict[str, Any], url: str = "") -> "Job":
        """Create Job from API response."""
        result = None
        if data.get("result"):
            r = data["result"]
            result = ContentResult(
                url=r.get("url", url),
                content=r.get("content"),
                error=r.get("error"),
                metadata=r.get("metadata", {}),
            )

        return cls(
            id=data["id"],
            url=result.url if result else url,
            status=JobStatus(data["status"]),
            queued_at=datetime.fromisoformat(data["queued_at"].replace("Z", "+00:00")),
            started_at=(
                datetime.fromisoformat(data["started_at"].replace("Z", "+00:00"))
                if data.get("started_at")
                else None
            ),
            completed_at=(
                datetime.fromisoformat(data["completed_at"].replace("Z", "+00:00"))
                if data.get("completed_at")
                else None
            ),
            execution_time_ms=data.get("execution_time_ms"),
            result=result,
        )


@dataclass
class PageJob:
    """A page URL with its associated job."""

    url: str
    """The URL to fetch."""

    job_id: str
    """The job ID for tracking."""


@dataclass
class Session:
    """Represents a browser session with multiple page jobs."""

    id: str
    """Unique session identifier."""

    status: str
    """Session status."""

    pages: list[PageJob]
    """List of pages and their job IDs."""

    @property
    def job_ids(self) -> list[str]:
        """Get all job IDs in this session."""
        return [p.job_id for p in self.pages]

    @classmethod
    def from_api_response(cls, data: dict[str, Any]) -> "Session":
        """Create Session from API response."""
        pages = [PageJob(url=p["url"], job_id=p["id"]) for p in data.get("pages", [])]
        return cls(
            id=data["id"],
            status=data["status"],
            pages=pages,
        )
