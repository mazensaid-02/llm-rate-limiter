import threading


class ConcurrencyLimiter:
    def __init__(self, max_concurrent_requests: int) -> None:
        if isinstance(max_concurrent_requests, bool) or not isinstance(
            max_concurrent_requests, int
        ):
            raise TypeError("Maximum concurrent requests must be an integer.")

        if max_concurrent_requests <= 0:
            raise ValueError("Maximum concurrent requests must be positive.")

        self._semaphore = threading.BoundedSemaphore(
            max_concurrent_requests
        )

    def acquire(self) -> bool:
        return self._semaphore.acquire(blocking=False)

    def release(self) -> None:
        self._semaphore.release()