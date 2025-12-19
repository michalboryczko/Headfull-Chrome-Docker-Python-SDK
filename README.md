# Headfull Chrome SDK

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python)](https://www.python.org/)
[![PyPI](https://img.shields.io/badge/PyPI-headfull--chrome-blue?logo=pypi)](https://pypi.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://github.com/michalboryczko/headfull-chrome-sdk/actions/workflows/ci.yml/badge.svg)](https://github.com/michalboryczko/headfull-chrome-sdk/actions/workflows/ci.yml)

Python SDK for the [Headfull Chrome](https://github.com/michalboryczko/headfull-chrome) API - fetch web content using a real browser with anti-bot detection resistance.

## Features

- **Sync and Async Clients** - Use `HeadfullChrome` for synchronous code or `AsyncHeadfullChrome` for async/await
- **Simple API** - One-liner to fetch page content
- **Parallel Fetching** - Fetch multiple URLs concurrently with separate browser sessions
- **Session Management** - Low-level API for fine-grained control over browser sessions and jobs
- **Proxy Support** - Per-session proxy configuration
- **Type-Safe** - Full type hints and mypy strict mode support

## Installation

```bash
pip install headfull-chrome
```

Or install from source:

```bash
git clone https://github.com/michalboryczko/headfull-chrome-sdk.git
cd headfull-chrome-sdk
pip install -e .
```

## Quick Start

### Sync Usage

```python
from headfull_chrome import HeadfullChrome

with HeadfullChrome() as client:
    result = client.fetch_content("https://example.com")
    print(result.content)
```

### Async Usage

```python
import asyncio
from headfull_chrome import AsyncHeadfullChrome

async def main():
    async with AsyncHeadfullChrome() as client:
        result = await client.fetch_content("https://example.com")
        print(result.content)

asyncio.run(main())
```

## Usage Examples

### Fetch Multiple Pages (Sequential)

Pages are loaded one after another in the same browser session:

```python
from headfull_chrome import HeadfullChrome, SessionConfig

with HeadfullChrome() as client:
    results = client.fetch_contents(
        urls=["https://example.com", "https://example.org"],
        config=SessionConfig(delay_between_requests=2),
    )

    for result in results:
        print(f"{result.url}: {len(result.content)} bytes")
```

### Fetch Multiple Pages (Parallel)

Each URL gets its own browser session for maximum speed:

```python
from headfull_chrome import HeadfullChrome

with HeadfullChrome() as client:
    results = client.fetch_parallel([
        "https://site1.com",
        "https://site2.com",
        "https://site3.com",
    ])
```

### Use a Proxy

```python
from headfull_chrome import HeadfullChrome, SessionConfig

config = SessionConfig(proxy_server="http://proxy.example.com:8080")

with HeadfullChrome() as client:
    result = client.fetch_content("https://example.com", config=config)
```

### Low-Level API Access

For more control, use sessions and jobs directly:

```python
from headfull_chrome import HeadfullChrome

with HeadfullChrome() as client:
    session = client.create_session([
        "https://example.com",
        "https://example.org",
    ])

    print(f"Session ID: {session.id}")
    print(f"Job IDs: {session.job_ids}")

    jobs = client.wait_for_jobs(session.job_ids, timeout=120)

    for job in jobs:
        if job.is_success:
            print(f"OK {job.url}: {len(job.result.content)} bytes")
        else:
            print(f"FAIL {job.url}: {job.result.error}")
```

## API Reference

### Client Classes

#### `HeadfullChrome` (Sync) / `AsyncHeadfullChrome` (Async)

Both clients have the same methods (sync/async variants):

| Method | Description |
|--------|-------------|
| `health_check()` | Check if API is running |
| `fetch_content(url, config)` | Fetch single URL |
| `fetch_contents(urls, config)` | Fetch multiple URLs sequentially |
| `fetch_parallel(urls, config)` | Fetch multiple URLs in parallel |
| `create_session(urls, config)` | Create a browser session |
| `create_sessions(requests)` | Create multiple sessions |
| `get_job(job_id)` | Get job status |
| `wait_for_job(job_id, timeout)` | Wait for job completion |
| `wait_for_jobs(job_ids, timeout)` | Wait for multiple jobs |

### Configuration

```python
# Custom API URL
client = HeadfullChrome(base_url="http://localhost:8000")

# Custom timeout
client = HeadfullChrome(timeout=60.0)
```

### Models

#### `SessionConfig`

```python
SessionConfig(
    delay_between_requests=5,  # Seconds between page loads
    proxy_server="http://proxy:8080",  # Optional proxy
)
```

#### `ContentResult`

```python
result.url       # URL that was fetched
result.content   # HTML content (if success)
result.error     # Error message (if failed)
result.success   # Boolean: was fetch successful?
```

#### `Job`

```python
job.id               # Unique job ID
job.url              # URL being fetched
job.status           # JobStatus enum
job.is_complete      # True if finished
job.is_success       # True if completed successfully
job.result           # ContentResult
job.execution_time_ms  # Processing time
```

### Exceptions

| Exception | Description |
|-----------|-------------|
| `HeadfullChromeError` | Base exception |
| `APIError` | API returned an error |
| `JobNotFoundError` | Job ID doesn't exist |
| `JobTimeoutError` | Job didn't complete in time |
| `JobFailedError` | Job failed during processing |

## Error Handling

```python
from headfull_chrome import (
    HeadfullChrome,
    JobTimeoutError,
    JobFailedError,
    APIError,
)

with HeadfullChrome() as client:
    try:
        result = client.fetch_content("https://example.com", timeout=30)
    except JobTimeoutError as e:
        print(f"Timed out waiting for {e.job_id}")
    except JobFailedError as e:
        print(f"Job failed: {e.error}")
    except APIError as e:
        print(f"API error ({e.status_code}): {e.message}")
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run linter
ruff check .

# Run type checker
mypy headfull_chrome
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT