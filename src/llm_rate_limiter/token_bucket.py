
import math
import threading
import time


def _validate_positive_finite(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be an integer or float.")

    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite positive number.")


class TokenBucket:
    def __init__(
        self,
        capacity: float,
        refill_rate: float,
    ) -> None:
        _validate_positive_finite(capacity, "Capacity")
        _validate_positive_finite(refill_rate, "Refill rate")

        self.capacity = capacity
        self.refill_rate = refill_rate
        self._tokens = capacity
        self._last_refill_time = time.monotonic()
        self._lock = threading.Lock()

    @property
    def tokens(self) -> float:
        with self._lock:
            return self._tokens

    def refill(self) -> None:
        with self._lock:
            self._refill()

    def _refill(self) -> None:
        current_time = time.monotonic()
        elapsed_time = current_time - self._last_refill_time

        replenished_tokens = elapsed_time * self.refill_rate

        self._tokens = min(
            self.capacity,
            self._tokens + replenished_tokens,
        )

        self._last_refill_time = current_time

    def consume(self, cost: float = 1) -> bool:
        _validate_positive_finite(cost, "Cost")

        if cost > self.capacity:
            raise ValueError("Cost cannot exceed bucket capacity.")

        with self._lock:
            self._refill()

            if self._tokens < cost:
                return False

            self._tokens -= cost
            return True