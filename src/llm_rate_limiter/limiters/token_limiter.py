import math

from llm_rate_limiter.token_bucket import TokenBucket


class TokenLimiter:
    def __init__(
        self,
        tokens_per_minute: float,
        burst_capacity: float | None = None,
    ) -> None:
        if isinstance(tokens_per_minute, bool) or not isinstance(
            tokens_per_minute, (int, float)
        ):
            raise TypeError("Tokens per minute must be an integer or float.")

        if tokens_per_minute <= 0 or not math.isfinite(tokens_per_minute):
            raise ValueError("Tokens per minute must be finite and positive.")

        if burst_capacity is None:
            burst_capacity = max(1.0, tokens_per_minute)

        if isinstance(burst_capacity, bool) or not isinstance(
            burst_capacity, (int, float)
        ):
            raise TypeError("Burst capacity must be an integer or float.")

        if not math.isfinite(burst_capacity) or burst_capacity < 1:
            raise ValueError("Burst capacity must be finite and at least 1.")

        self._bucket = TokenBucket(
            capacity=burst_capacity,
            refill_rate=tokens_per_minute / 60,
        )

    def allow_tokens(self, token_count: float) -> bool:
        return self._bucket.consume(cost=token_count)