import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from llm_rate_limiter.limiters.concurrency_limiter import ConcurrencyLimiter


def test_creates_limiter_with_valid_configuration() -> None:
    limiter = ConcurrencyLimiter(max_concurrent_requests=3)

    assert limiter.acquire() is True


def test_allows_requests_up_to_maximum_concurrency() -> None:
    limiter = ConcurrencyLimiter(max_concurrent_requests=3)

    assert limiter.acquire() is True
    assert limiter.acquire() is True
    assert limiter.acquire() is True
    assert limiter.acquire() is False


def test_allows_request_after_release() -> None:
    limiter = ConcurrencyLimiter(max_concurrent_requests=1)

    assert limiter.acquire() is True
    assert limiter.acquire() is False

    limiter.release()

    assert limiter.acquire() is True


def test_rejects_release_without_acquisition() -> None:
    limiter = ConcurrencyLimiter(max_concurrent_requests=1)

    with pytest.raises(ValueError):
        limiter.release()


@pytest.mark.parametrize("limit", [0, -1])
def test_rejects_invalid_limits(limit: int) -> None:
    with pytest.raises(ValueError):
        ConcurrencyLimiter(max_concurrent_requests=limit)


@pytest.mark.parametrize("limit", [True, False, 1.5, "3", None, [], {}])
def test_rejects_invalid_limit_types(limit: object) -> None:
    with pytest.raises(TypeError):
        ConcurrencyLimiter(max_concurrent_requests=limit)

def test_concurrent_acquisitions_respect_limit() -> None:
    max_concurrent = 3
    worker_count = 10

    limiter = ConcurrencyLimiter(max_concurrent_requests=max_concurrent)

    start_barrier = threading.Barrier(worker_count + 1)
    attempts_barrier = threading.Barrier(worker_count + 1)

    def worker() -> bool:
        start_barrier.wait()

        acquired = limiter.acquire()

        # Keep acquired slots until every worker has tried.
        attempts_barrier.wait()

        if acquired:
            limiter.release()

        return acquired

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = [executor.submit(worker) for _ in range(worker_count)]

        start_barrier.wait()
        attempts_barrier.wait()

        results = [future.result() for future in futures]

    assert sum(results) == max_concurrent