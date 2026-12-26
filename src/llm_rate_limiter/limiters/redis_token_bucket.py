
import math

import redis


class RedisTokenBucket:
    _CONSUME_SCRIPT = """
    local key = KEYS[1]

    local capacity = tonumber(ARGV[1])
    local refill_rate = tonumber(ARGV[2])
    local cost = tonumber(ARGV[3])
    local ttl = tonumber(ARGV[4])

    local time = redis.call("TIME")
    local now = tonumber(time[1]) + tonumber(time[2]) / 1000000

    local tokens = redis.call("HGET", key, "tokens")
    local last_refill = redis.call("HGET", key, "last_refill")

    if tokens == false then
        tokens = capacity
        last_refill = now
    else
        tokens = tonumber(tokens)
        last_refill = tonumber(last_refill)

        now = math.max(now, last_refill)

        local elapsed = now - last_refill
        local replenished = elapsed * refill_rate

        tokens = math.min(capacity, tokens + replenished)
    end

    local allowed = 0

    if tokens >= cost then
        tokens = tokens - cost
        allowed = 1
    end

    redis.call(
        "HSET",
        key,
        "tokens", tokens,
        "last_refill", now
    )

    redis.call("EXPIRE", key, ttl)

    return allowed
    """

    def __init__(
        self,
        client: redis.Redis,
        key: str,
        capacity: float,
        refill_rate: float,
    ) -> None:
        if not isinstance(client, redis.Redis):
            raise TypeError("Client must be a Redis client.")

        if not isinstance(key, str) or not key.strip():
            raise ValueError("Key must be a non-empty string.")

        self._validate_positive_finite(capacity, "Capacity")
        self._validate_positive_finite(refill_rate, "Refill rate")

        self._client = client
        self._key = key
        self._capacity = capacity
        self._refill_rate = refill_rate

        self._consume_script = self._client.register_script(
            self._CONSUME_SCRIPT
        )

    @staticmethod
    def _validate_positive_finite(
        value: object,
        name: str,
    ) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{name} must be an integer or float.")

        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number.")

    def consume(self, cost: float = 1) -> bool:
        self._validate_positive_finite(cost, "Cost")

        if cost > self._capacity:
            raise ValueError("Cost cannot exceed bucket capacity.")

        ttl = math.ceil(self._capacity / self._refill_rate) + 1

        result = self._consume_script(
            keys=[self._key],
            args=[
                self._capacity,
                self._refill_rate,
                cost,
                ttl,
            ],
        )

        return bool(result)
