from concurrent.futures import ThreadPoolExecutor

import pytest

from llm_rate_limiter.storage import InMemoryStorage


def test_stores_and_retrieves_value() -> None:
    storage = InMemoryStorage()
    value = object()

    storage.set("client-A", value)

    assert storage.get("client-A") is value


def test_stores_multiple_values() -> None:
    storage = InMemoryStorage()

    first = object()
    second = object()

    storage.set("client-A", first)
    storage.set("client-B", second)

    assert storage.get("client-A") is first
    assert storage.get("client-B") is second


def test_updates_existing_value() -> None:
    storage = InMemoryStorage()

    first = object()
    second = object()

    storage.set("client-A", first)
    storage.set("client-A", second)

    assert storage.get("client-A") is second


def test_raises_key_error_for_missing_key() -> None:
    storage = InMemoryStorage()

    with pytest.raises(KeyError):
        storage.get("unknown-client")
def test_deletes_value() -> None:
    storage = InMemoryStorage()
    storage.set("client-A", object())

    storage.delete("client-A")

    with pytest.raises(KeyError):
        storage.get("client-A")


def test_raises_key_error_when_deleting_missing_key() -> None:
    storage = InMemoryStorage()

    with pytest.raises(KeyError):
        storage.delete("unknown-client")


def test_clears_all_values() -> None:
    storage = InMemoryStorage()

    storage.set("client-A", object())
    storage.set("client-B", object())

    storage.clear()

    with pytest.raises(KeyError):
        storage.get("client-A")

    with pytest.raises(KeyError):
        storage.get("client-B")
def test_handles_concurrent_access() -> None:
    storage = InMemoryStorage()
    worker_count = 100

    def worker(index: int) -> None:
        key = f"client-{index}"
        value = f"value-{index}"

        storage.set(key, value)
        assert storage.get(key) == value

    with ThreadPoolExecutor(max_workers=10) as executor:
        list(executor.map(worker, range(worker_count)))

    assert len(storage._data) == worker_count