import math
import time


class TokenBucket:
    def __init__(
        self,
        capacity: float,
        refill_rate: float,
    ) -> None:
        if not math.isfinite(capacity) or capacity <= 0:
            raise ValueError("Capacity must be a finite positive number.")

        if not math.isfinite(refill_rate) or refill_rate <= 0:
            raise ValueError("Refill rate must be a finite positive number.")

        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self._last_refill_time = time.monotonic()

    def refill(self) -> None:
        current_time = time.monotonic()

        elapsed_time = current_time - self._last_refill_time

        replenished_tokens = elapsed_time * self.refill_rate

        self.tokens = min(
            self.capacity,
            self.tokens + replenished_tokens,
        )

        self._last_refill_time = current_time

    def consume(self, cost: float = 1) -> bool:
        if not math.isfinite(cost) or cost <= 0:
            raise ValueError("Cost must be a finite positive number.")

        if cost > self.capacity:
            raise ValueError("Cost cannot exceed bucket capacity.")

        self.refill()

        if self.tokens < cost:
            return False

        self.tokens -= cost
        return True
