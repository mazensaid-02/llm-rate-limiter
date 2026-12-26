# llm-rate-limiter

A lightweight, reusable Python library for controlling LLM API consumption through request limits, token quotas, and concurrency controls.

`llm-rate-limiter` provides thread-safe in-memory rate limiting and Redis-backed token bucket storage for applications that need to manage LLM API usage.

## Features

- **Request limiting (RPM):** Control the number of requests allowed per minute.
- **Token limiting (TPM):** Control token consumption per minute.
- **Concurrency limiting:** Restrict the number of simultaneous operations.
- **Token bucket algorithm:** Support burst capacity and gradual token refill.
- **In-memory storage:** Thread-safe local storage.
- **Redis-backed rate limiting:** Share rate-limit state across application instances using atomic Redis operations.
- **Optional Redis dependency:** Install Redis support only when needed.
- **Python 3.11+:** Modern Python support.

## Installation

Install the library:

```bash
pip install llm-rate-limiter-kit
```

Install with Redis support:

```bash
pip install "llm-rate-limiter-kit[redis]"
```

For development:

```bash
git clone https://github.com/mazensaid-02/llm-rate-limiter.git
cd llm-rate-limiter
pip install -e ".[dev,redis]"
```

> The package is not yet published to PyPI. Until its first release, install it from the Git repository or your local source.

## Quick start

### Request limiter

Control requests per minute:

```python
from llm_rate_limiter.limiters.request_limiter import RequestLimiter

limiter = RequestLimiter(requests_per_minute=60)

if limiter.allow_request():
    print("Request allowed")
else:
    print("Rate limit exceeded")
```

### Token limiter

Control token consumption per minute:

```python
from llm_rate_limiter.limiters.token_limiter import TokenLimiter

limiter = TokenLimiter(tokens_per_minute=100_000)

if limiter.allow_tokens(1_500):
    print("Token consumption allowed")
else:
    print("Token limit exceeded")
```

### Concurrency limiter

Restrict simultaneous operations:

```python
from llm_rate_limiter.limiters.concurrency_limiter import ConcurrencyLimiter

limiter = ConcurrencyLimiter(max_concurrent_requests=10)

if limiter.acquire():
    try:
        # Execute your operation
        pass
    finally:
        limiter.release()
else:
    print("Concurrency limit reached")
```

## Redis integration

Redis-backed rate limiting allows multiple application instances to share the same token bucket state.

### Start Redis

The repository includes a Docker Compose configuration:

```bash
docker compose up -d redis
```

Check Redis:

```bash
docker exec llm-rate-limiter-redis redis-cli ping
```

Expected output:

```text
PONG
```

### Use RedisTokenBucket

```python
import redis

from llm_rate_limiter.limiters.redis_token_bucket import RedisTokenBucket

client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True,
)

limiter = RedisTokenBucket(
    client=client,
    key="llm:rate-limit:user-123",
    capacity=10,
    refill_rate=1,
)

if limiter.consume():
    print("Request allowed")
else:
    print("Rate limit exceeded")
```

All application instances using the same Redis key must use the same capacity and refill rate.

The Redis implementation uses an atomic Lua script to update the token bucket, preventing concurrent requests from consuming the same available tokens.

## Development and testing

Run the test suite:

```bash
pytest -v
```

Run lint checks:

```bash
ruff check .
```

Redis integration tests require a running Redis server. Start the repository's Redis service before running the complete test suite:

```bash
docker compose up -d redis
```
## Benchmarks

The project includes a benchmark runner comparing the in-memory and Redis-backed token bucket implementations.

### Run benchmarks

Start Redis:

```bash
docker compose up -d
```

Run:

```bash
python benchmarks/benchmark.py
```

### Scenarios

The benchmark measures four scenarios:

1. In-memory TokenBucket — sequential execution.
2. RedisTokenBucket — sequential execution.
3. In-memory TokenBucket — four concurrent threads.
4. RedisTokenBucket — four concurrent threads.

Each scenario performs 10,000 operations.

### Metrics

- **Throughput:** operations per second.
- **Average latency:** mean time per operation.
- **P50:** median latency.
- **P95:** latency below which 95% of operations complete.
- **P99:** latency below which 99% of operations complete.

### Interpretation

The in-memory implementation operates locally within the Python process, while Redis requires client-server communication and atomic script execution.

Redis is designed to provide shared rate-limit state across application instances. Therefore, raw throughput is only one part of the comparison.

Results depend on hardware, operating system, Redis deployment, network latency, and workload. The included runner performs a single measurement per scenario, so results should be treated as indicative rather than universal performance claims.

## Project status

This project is under active development.

Planned improvements include:

- Usage examples and expanded documentation.
- Performance benchmarks.
- GitHub Actions continuous integration.

## Examples

Runnable examples are available in the [`examples/`](examples/) directory:

- [Basic usage](examples/basic_usage.py)
- [Request limiter](examples/request_limiter.py)
- [Token limiter](examples/token_limiter.py)
- [Concurrency limiter](examples/concurrency_limiter.py)
- [Redis-backed limiter](examples/redis_usage.py)

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.