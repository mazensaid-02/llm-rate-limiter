
import pytest

from llm_rate_limiter.limiters.request_limiter import RequestLimiter

# 1. Initialization

def test_creates_limiter_with_valid_configuration() -> None:
    limiter = RequestLimiter(
        requests_per_minute=60,
        burst_capacity=10,
    )

    assert limiter.allow_request() is True


# 2. Burst capacity

def test_allows_requests_up_to_burst_capacity() -> None:
    limiter = RequestLimiter(
        requests_per_minute=60,
        burst_capacity=3,
    )

    assert limiter.allow_request() is True
    assert limiter.allow_request() is True
    assert limiter.allow_request() is True
    assert limiter.allow_request() is False


def test_default_burst_capacity_equals_requests_per_minute() -> None:
    limiter = RequestLimiter(requests_per_minute=3)

    assert limiter.allow_request() is True
    assert limiter.allow_request() is True
    assert limiter.allow_request() is True
    assert limiter.allow_request() is False


def test_default_burst_capacity_is_at_least_one() -> None:
    limiter = RequestLimiter(requests_per_minute=0.5)

    assert limiter.allow_request() is True
    assert limiter.allow_request() is False


# 3. Request handling

def test_rejected_request_does_not_consume_tokens() -> None:
    limiter = RequestLimiter(
        requests_per_minute=60,
        burst_capacity=1,
    )

    assert limiter.allow_request() is True
    assert limiter.allow_request() is False
    assert limiter.allow_request() is False


# 4. Refill behavior

def test_allows_request_after_refill(monkeypatch) -> None:
    current_time = 100.0

    def fake_monotonic() -> float:
        return current_time

    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        fake_monotonic,
    )

    limiter = RequestLimiter(
        requests_per_minute=60,
        burst_capacity=1,
    )

    assert limiter.allow_request() is True
    assert limiter.allow_request() is False

    current_time += 1.0

    assert limiter.allow_request() is True


def test_refill_rate_matches_requests_per_minute(monkeypatch) -> None:
    current_time = 100.0

    def fake_monotonic() -> float:
        return current_time

    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        fake_monotonic,
    )

    limiter = RequestLimiter(
        requests_per_minute=120,
        burst_capacity=2,
    )

    assert limiter.allow_request() is True
    assert limiter.allow_request() is True
    assert limiter.allow_request() is False

    current_time += 0.5

    assert limiter.allow_request() is True


# 5. RPM validation

@pytest.mark.parametrize(
    "requests_per_minute",
    [
        0,
        -1,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_rejects_invalid_requests_per_minute(
    requests_per_minute: float,
) -> None:
    with pytest.raises(ValueError):
        RequestLimiter(requests_per_minute=requests_per_minute)


@pytest.mark.parametrize(
    "requests_per_minute",
    [
        "60",
        None,
        True,
        False,
        [],
        {},
    ],
)
def test_rejects_invalid_requests_per_minute_types(
    requests_per_minute: object,
) -> None:
    with pytest.raises(TypeError):
        RequestLimiter(requests_per_minute=requests_per_minute)


# 6. Burst capacity validation

@pytest.mark.parametrize(
    "burst_capacity",
    [
        0,
        -1,
        0.5,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_rejects_invalid_burst_capacity(
    burst_capacity: float,
) -> None:
    with pytest.raises(ValueError):
        RequestLimiter(
            requests_per_minute=60,
            burst_capacity=burst_capacity,
        )


@pytest.mark.parametrize(
    "burst_capacity",
    [
        "10",
        True,
        False,
        [],
        {},
    ],
)
def test_rejects_invalid_burst_capacity_types(
    burst_capacity: object,
) -> None:
    with pytest.raises(TypeError):
        RequestLimiter(
            requests_per_minute=60,
            burst_capacity=burst_capacity,
        )


# 7. Boundary conditions

def test_accepts_burst_capacity_equal_to_one() -> None:
    limiter = RequestLimiter(
        requests_per_minute=60,
        burst_capacity=1,
    )

    assert limiter.allow_request() is True
    assert limiter.allow_request() is False


def test_accepts_fractional_requests_per_minute() -> None:
    limiter = RequestLimiter(
        requests_per_minute=0.5,
        burst_capacity=1,
    )

    assert limiter.allow_request() is True
    assert limiter.allow_request() is False
