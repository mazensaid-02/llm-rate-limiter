import threading
from typing import Generic, TypeVar

T = TypeVar("T")


class InMemoryStorage(Generic[T]):
    def __init__(self) -> None:
        self._data: dict[str, T] = {}
        self._lock = threading.Lock()

    def set(self, key: str, value: T) -> None:
        with self._lock:
            self._data[key] = value

    def get(self, key: str) -> T:
        with self._lock:
            return self._data[key]

    def delete(self, key: str) -> None:
        with self._lock:
            del self._data[key]

    def clear(self) -> None:
        with self._lock:
            self._data.clear()