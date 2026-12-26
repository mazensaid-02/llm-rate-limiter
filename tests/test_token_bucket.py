
from types import SimpleNamespace

import pytest

from llm_rate_limiter.token_bucket import TokenBucket


def test_bucket_starts_full():
    bucket = TokenBucket(capacity=10, refill_rate=2)

    assert bucket.tokens == 10
    assert bucket.capacity == 10
    assert bucket.refill_rate == 2


def test_refill_adds_tokens(monkeypatch):
    current_time = [100.0]

    fake_time = SimpleNamespace(
        monotonic=lambda: current_time[0]
    )
    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time",
        fake_time,
    )

    bucket = TokenBucket(capacity=10, refill_rate=2)

    bucket.tokens = 3
    current_time[0] = 102.0

    bucket.refill()

    assert bucket.tokens == 7


def test_refill_does_not_exceed_capacity():
    bucket = TokenBucket(capacity=10, refill_rate=2)

    bucket.tokens = 9
    bucket._last_refill_time -= 10

    bucket.refill()

    assert bucket.tokens == 10


def test_consume_succeeds_when_tokens_are_available():
    bucket = TokenBucket(capacity=10, refill_rate=2)

    result = bucket.consume(3)

    assert result is True
    assert bucket.tokens < 7.01
    assert bucket.tokens >= 7


def test_consume_fails_when_tokens_are_insufficient():
    bucket = TokenBucket(capacity=10, refill_rate=2)

    bucket.tokens = 2

    result = bucket.consume(5)

    assert result is False
    assert bucket.tokens < 2.01
    assert bucket.tokens >= 2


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

@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_constructor_rejects_non_finite_values(value):
    with pytest.raises(ValueError):
        TokenBucket(value, 2)

    with pytest.raises(ValueError):
        TokenBucket(10, value)


@pytest.mark.parametrize("cost", [float("nan"), float("inf"), float("-inf")])
def test_consume_rejects_non_finite_cost(cost):
    bucket = TokenBucket(10, 2)

    with pytest.raises(ValueError):
        bucket.consume(cost)