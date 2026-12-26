
from concurrent.futures import ThreadPoolExecutor

import pytest

from llm_rate_limiter.token_bucket import TokenBucket


def test_bucket_starts_full():
    bucket = TokenBucket(capacity=10, refill_rate=2)

    assert bucket.tokens == 10
    assert bucket.capacity == 10
    assert bucket.refill_rate == 2


def test_refill_adds_tokens(monkeypatch):
    current_time = [100.0]

    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        lambda: current_time[0],
    )

    bucket = TokenBucket(capacity=10, refill_rate=2)

    bucket.consume(7)
    current_time[0] = 102.0

    bucket.refill()

    assert bucket.tokens == 7


def test_refill_does_not_exceed_capacity(monkeypatch):
    current_time = [100.0]

    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        lambda: current_time[0],
    )

    bucket = TokenBucket(capacity=10, refill_rate=2)

    bucket.consume(1)
    current_time[0] = 110.0

    bucket.refill()

    assert bucket.tokens == 10


def test_consume_succeeds_when_tokens_are_available(monkeypatch):
    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        lambda: 100.0,
    )

    bucket = TokenBucket(capacity=10, refill_rate=2)
    bucket.consume(5)

    result = bucket.consume(3)

    assert result is True
    assert bucket.tokens == 2


def test_consume_fails_when_tokens_are_insufficient(monkeypatch):
    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        lambda: 100.0,
    )

    bucket = TokenBucket(capacity=10, refill_rate=2)
    bucket.consume(8)

    result = bucket.consume(5)

    assert result is False
    assert bucket.tokens == 2


@pytest.mark.parametrize("cost", [0, -1])
def test_consume_rejects_non_positive_cost(cost):
    bucket = TokenBucket(capacity=10, refill_rate=2)

    with pytest.raises(ValueError):
        bucket.consume(cost)


def test_consume_rejects_cost_above_capacity():
    bucket = TokenBucket(capacity=10, refill_rate=2)

    with pytest.raises(ValueError):
        bucket.consume(11)


@pytest.mark.parametrize(
    "capacity, refill_rate",
    [
        (0, 2),
        (-1, 2),
        (10, 0),
        (10, -1),
    ],
)
def test_constructor_rejects_invalid_configuration(
    capacity,
    refill_rate,
):
    with pytest.raises(ValueError):
        TokenBucket(capacity, refill_rate)


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_constructor_rejects_non_finite_values(value):
    with pytest.raises(ValueError):
        TokenBucket(value, 2)

    with pytest.raises(ValueError):
        TokenBucket(10, value)


@pytest.mark.parametrize(
    "cost",
    [float("nan"), float("inf"), float("-inf")],
)
def test_consume_rejects_non_finite_cost(cost):
    bucket = TokenBucket(10, 2)

    with pytest.raises(ValueError):
        bucket.consume(cost)


@pytest.mark.parametrize(
    "value",
    ["10", None, True, False, [], {}],
)
def test_constructor_rejects_invalid_types(value):
    with pytest.raises(TypeError):
        TokenBucket(value, 2)

    with pytest.raises(TypeError):
        TokenBucket(10, value)


@pytest.mark.parametrize(
    "cost",
    ["5", None, True, False, [], {}],
)
def test_consume_rejects_invalid_cost_types(cost):
    bucket = TokenBucket(10, 2)

    with pytest.raises(TypeError):
        bucket.consume(cost)


def test_tokens_property_is_read_only():
    bucket = TokenBucket(capacity=10, refill_rate=2)

    with pytest.raises(AttributeError):
        bucket.tokens = 5


def test_concurrent_consumption_does_not_exceed_capacity(monkeypatch):
    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        lambda: 100.0,
    )

    bucket = TokenBucket(capacity=10, refill_rate=1)

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(
            executor.map(
                lambda _: bucket.consume(1),
                range(100),
            )
        )

    successful_requests = sum(results)
    rejected_requests = len(results) - successful_requests

    assert successful_requests == 10
    assert rejected_requests == 90
    assert bucket.tokens == 0
