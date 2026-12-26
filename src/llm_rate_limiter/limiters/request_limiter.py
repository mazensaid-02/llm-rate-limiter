
import math

from llm_rate_limiter.token_bucket import TokenBucket


class RequestLimiter:
    def __init__(
        self,
        requests_per_minute: float,
        burst_capacity: float | None = None,
    ) -> None:
        if isinstance(requests_per_minute, bool) or not isinstance(
            requests_per_minute, (int, float)
        ):
            raise TypeError("Requests per minute must be an integer or float.")

        if requests_per_minute <= 0 or not math.isfinite(requests_per_minute):
            raise ValueError("Requests per minute must be finite and positive.")

        if burst_capacity is None:
            burst_capacity = max(1.0, requests_per_minute)

        if isinstance(burst_capacity, bool) or not isinstance(
            burst_capacity, (int, float)
        ):
            raise TypeError("Burst capacity must be an integer or float.")

        if not math.isfinite(burst_capacity) or burst_capacity < 1:
            raise ValueError("Burst capacity must be finite and at least 1.")

        self._bucket = TokenBucket(
            capacity=burst_capacity,
            refill_rate=requests_per_minute / 60,
        )

    def allow_request(self) -> bool:
        return self._bucket.consume()
