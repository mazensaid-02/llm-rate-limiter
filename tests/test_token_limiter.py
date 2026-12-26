import pytest

from llm_rate_limiter.limiters.token_limiter import TokenLimiter


def test_creates_limiter_with_valid_configuration() -> None:
    limiter = TokenLimiter(
        tokens_per_minute=600,
        burst_capacity=100,
    )

    assert limiter.allow_tokens(50) is True


def test_allows_tokens_up_to_burst_capacity() -> None:
    limiter = TokenLimiter(
        tokens_per_minute=600,
        burst_capacity=100,
    )

    assert limiter.allow_tokens(50) is True
    assert limiter.allow_tokens(40) is True
    assert limiter.allow_tokens(20) is False


def test_rejects_token_consumption_when_insufficient_tokens() -> None:
    limiter = TokenLimiter(
        tokens_per_minute=600,
        burst_capacity=50,
    )

    assert limiter.allow_tokens(50) is True
    assert limiter.allow_tokens(1) is False
def test_allows_tokens_after_refill(monkeypatch) -> None:
    current_time = 100.0

    def fake_monotonic() -> float:
        return current_time

    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        fake_monotonic,
    )

    limiter = TokenLimiter(
        tokens_per_minute=600,
        burst_capacity=10,
    )

    assert limiter.allow_tokens(10) is True
    assert limiter.allow_tokens(1) is False

    current_time += 1.0

    assert limiter.allow_tokens(10) is True


def test_refill_rate_matches_tokens_per_minute(monkeypatch) -> None:
    current_time = 100.0

    def fake_monotonic() -> float:
        return current_time

    monkeypatch.setattr(
        "llm_rate_limiter.token_bucket.time.monotonic",
        fake_monotonic,
    )

    limiter = TokenLimiter(
        tokens_per_minute=120,
        burst_capacity=10,
    )

    assert limiter.allow_tokens(10) is True

    current_time += 1.0

    assert limiter.allow_tokens(2) is True
    assert limiter.allow_tokens(1) is False
@pytest.mark.parametrize(
    "tokens_per_minute",
    [
        0,
        -1,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_rejects_invalid_tokens_per_minute(
    tokens_per_minute: float,
) -> None:
    with pytest.raises(ValueError):
        TokenLimiter(tokens_per_minute=tokens_per_minute)


@pytest.mark.parametrize(
    "tokens_per_minute",
    ["600", None, True, False, [], {}],
)
def test_rejects_invalid_tokens_per_minute_types(
    tokens_per_minute: object,
) -> None:
    with pytest.raises(TypeError):
        TokenLimiter(tokens_per_minute=tokens_per_minute)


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
        TokenLimiter(
            tokens_per_minute=600,
            burst_capacity=burst_capacity,
        )


@pytest.mark.parametrize(
    "burst_capacity",
    ["100", True, False, [], {}],
)
def test_rejects_invalid_burst_capacity_types(
    burst_capacity: object,
) -> None:
    with pytest.raises(TypeError):
        TokenLimiter(
            tokens_per_minute=600,
            burst_capacity=burst_capacity,
        )


def test_accepts_fractional_tokens_per_minute() -> None:
    limiter = TokenLimiter(
        tokens_per_minute=0.5,
        burst_capacity=1,
    )

    assert limiter.allow_tokens(1) is True
    assert limiter.allow_tokens(1) is False


def test_rejects_token_count_exceeding_burst_capacity() -> None:
    limiter = TokenLimiter(
        tokens_per_minute=600,
        burst_capacity=10,
    )

    with pytest.raises(ValueError):
        limiter.allow_tokens(11)