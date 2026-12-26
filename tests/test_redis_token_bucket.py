import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
import redis

from llm_rate_limiter.limiters.redis_token_bucket import RedisTokenBucket


@pytest.fixture
def redis_client():
    client = redis.Redis(
        host="localhost",
        port=6379,
        decode_responses=True,
    )

    try:
        client.ping()
    except redis.exceptions.RedisError as exc:
        client.close()

        if os.getenv("CI") == "true":
            raise RuntimeError(
                "Redis is required but unavailable in CI."
            ) from exc

        pytest.skip(f"Redis is not available: {exc}")

    yield client

    client.close()


@pytest.fixture
def bucket(redis_client):
    key = f"test:rate-limiter:{uuid.uuid4()}"

    try:
        yield RedisTokenBucket(
            client=redis_client,
            key=key,
            capacity=5,
            refill_rate=1,
        )
    finally:
        redis_client.delete(key)


# Basic consumption tests

def test_new_bucket_starts_full(bucket):
    assert bucket.consume(5) is True


def test_bucket_rejects_when_empty(bucket):
    assert bucket.consume(5) is True
    assert bucket.consume(1) is False


def test_bucket_allows_consumption_within_capacity(bucket):
    assert bucket.consume(2) is True
    assert bucket.consume(2) is True
    assert bucket.consume(1) is True


def test_bucket_rejects_cost_above_capacity(bucket):
    with pytest.raises(ValueError):
        bucket.consume(6)


# Refill tests

def test_bucket_refills_over_time(redis_client):
    key = f"test:rate-limiter:{uuid.uuid4()}"

    try:
        bucket = RedisTokenBucket(
            redis_client,
            key,
            capacity=1,
            refill_rate=10,
        )

        assert bucket.consume() is True
        assert bucket.consume() is False

        time.sleep(0.2)

        assert bucket.consume() is True

    finally:
        redis_client.delete(key)


# Input validation tests

@pytest.mark.parametrize(
    "capacity",
    [0, -1, float("inf"), float("-inf"), float("nan")],
)
def test_invalid_capacity_raises_value_error(redis_client, capacity):
    with pytest.raises(ValueError):
        RedisTokenBucket(redis_client, "test:invalid-capacity", capacity, 1)


@pytest.mark.parametrize(
    "refill_rate",
    [0, -1, float("inf"), float("-inf"), float("nan")],
)
def test_invalid_refill_rate_raises_value_error(redis_client, refill_rate):
    with pytest.raises(ValueError):
        RedisTokenBucket(redis_client, "test:invalid-refill-rate", 5, refill_rate)


@pytest.mark.parametrize(
    "value",
    [True, False, "5", None],
)
def test_invalid_capacity_type_raises_type_error(redis_client, value):
    with pytest.raises(TypeError):
        RedisTokenBucket(redis_client, "test:invalid-type", value, 1)


@pytest.mark.parametrize(
    "cost",
    [0, -1, float("inf"), float("-inf"), float("nan")],
)
def test_invalid_cost_raises_value_error(bucket, cost):
    with pytest.raises(ValueError):
        bucket.consume(cost)


@pytest.mark.parametrize(
    "cost",
    [True, False, "1", None],
)
def test_invalid_cost_type_raises_type_error(bucket, cost):
    with pytest.raises(TypeError):
        bucket.consume(cost)


# Shared Redis state tests

def test_multiple_instances_share_bucket_state(redis_client):
    key = f"test:rate-limiter:{uuid.uuid4()}"

    try:
        bucket1 = RedisTokenBucket(redis_client, key, 5, 1)
        bucket2 = RedisTokenBucket(redis_client, key, 5, 1)

        assert bucket1.consume(4) is True
        assert bucket2.consume(2) is False

    finally:
        redis_client.delete(key)


# Concurrency tests

def test_concurrent_consumption_does_not_exceed_capacity(redis_client):
    key = f"test:rate-limiter:{uuid.uuid4()}"

    try:
        bucket = RedisTokenBucket(
            redis_client,
            key,
            capacity=20,
            refill_rate=0.001,
        )

        with ThreadPoolExecutor(max_workers=40) as executor:
            results = list(
                executor.map(
                    lambda _: bucket.consume(),
                    range(40),
                )
            )

        assert results.count(True) == 20
        assert results.count(False) == 20

    finally:
        redis_client.delete(key)
