
import math
import platform
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter_ns

import redis

from llm_rate_limiter.limiters.redis_token_bucket import RedisTokenBucket
from llm_rate_limiter.token_bucket import TokenBucket

# Benchmark configuration
OPERATIONS = 10_000
THREADS = 4

CAPACITY = OPERATIONS * 2
REFILL_RATE = OPERATIONS * 2

REDIS_KEY = "benchmarks:llm-rate-limiter"


def percentile(samples: list[int], percent: float) -> float:
    ordered = sorted(samples)
    index = math.ceil(percent / 100 * len(ordered)) - 1
    return ordered[index] / 1_000


def print_results(
    name: str,
    operations: int,
    allowed: int,
    elapsed_ns: int,
    latencies: list[int],
    threads: int | None = None,
) -> None:
    elapsed_seconds = elapsed_ns / 1_000_000_000

    print(f"\n{name}")
    print("-" * 40)
    print(f"Operations: {operations:,}")

    if threads is not None:
        print(f"Threads:    {threads}")

    print(f"Allowed:    {allowed:,}")
    print(f"Throughput: {operations / elapsed_seconds:,.2f} ops/sec")
    print(f"Average:    {sum(latencies) / len(latencies) / 1_000:.2f} Âus")
    print(f"P50:        {percentile(latencies, 50):.2f} Âus")
    print(f"P95:        {percentile(latencies, 95):.2f} Âus")
    print(f"P99:        {percentile(latencies, 99):.2f} Âus")


def run_benchmark(
    name: str,
    operation: Callable[[], bool],
    operations: int = OPERATIONS,
) -> None:
    latencies: list[int] = []
    allowed = 0

    start = perf_counter_ns()

    for _ in range(operations):
        operation_start = perf_counter_ns()
        result = operation()
        operation_end = perf_counter_ns()

        latencies.append(operation_end - operation_start)
        allowed += result

    elapsed_ns = perf_counter_ns() - start

    print_results(
        name=name,
        operations=operations,
        allowed=allowed,
        elapsed_ns=elapsed_ns,
        latencies=latencies,
    )


def run_concurrent_benchmark(
    name: str,
    operation: Callable[[], bool],
    operations: int = OPERATIONS,
    threads: int = THREADS,
) -> None:
    if operations <= 0 or threads <= 0:
        raise ValueError("Operations and threads must be positive.")

    if operations % threads != 0:
        raise ValueError("Operations must be divisible by threads.")

    operations_per_thread = operations // threads

    def worker() -> tuple[int, list[int]]:
        allowed = 0
        latencies: list[int] = []

        for _ in range(operations_per_thread):
            operation_start = perf_counter_ns()
            result = operation()
            operation_end = perf_counter_ns()

            latencies.append(operation_end - operation_start)
            allowed += result

        return allowed, latencies

    start = perf_counter_ns()

    with ThreadPoolExecutor(max_workers=threads) as executor:
        results = list(
            executor.map(
                lambda _: worker(),
                range(threads),
            )
        )

    elapsed_ns = perf_counter_ns() - start

    allowed = sum(result[0] for result in results)
    latencies = [
        latency
        for _, worker_latencies in results
        for latency in worker_latencies
    ]

    print_results(
        name=name,
        operations=operations,
        allowed=allowed,
        elapsed_ns=elapsed_ns,
        latencies=latencies,
        threads=threads,
    )


def main() -> None:
    print("LLM Rate Limiter Benchmarks")
    print("=" * 40)
    print(f"Python:     {sys.version.split()[0]}")
    print(f"Platform:   {platform.platform()}")
    print(f"Operations: {OPERATIONS:,}")
    print(f"Threads:    {THREADS}")

    # 1. In-memory sequential
    bucket = TokenBucket(
        capacity=CAPACITY,
        refill_rate=REFILL_RATE,
    )

    run_benchmark(
        name="In-memory TokenBucket (sequential)",
        operation=bucket.consume,
    )

    # 2. Redis sequential
    client = redis.Redis(
        host="localhost",
        port=6379,
        decode_responses=True,
    )

    try:
        client.ping()

        redis_bucket = RedisTokenBucket(
            client=client,
            key=REDIS_KEY,
            capacity=CAPACITY,
            refill_rate=REFILL_RATE,
        )

        client.delete(REDIS_KEY)

        run_benchmark(
            name="Redis TokenBucket (sequential)",
            operation=redis_bucket.consume,
        )

        # 3. In-memory concurrent
        concurrent_bucket = TokenBucket(
            capacity=CAPACITY,
            refill_rate=REFILL_RATE,
        )

        run_concurrent_benchmark(
            name="In-memory TokenBucket (4 threads)",
            operation=concurrent_bucket.consume,
        )

        # 4. Redis concurrent
        client.delete(REDIS_KEY)

        concurrent_redis_bucket = RedisTokenBucket(
            client=client,
            key=REDIS_KEY,
            capacity=CAPACITY,
            refill_rate=REFILL_RATE,
        )

        run_concurrent_benchmark(
            name="Redis TokenBucket (4 threads)",
            operation=concurrent_redis_bucket.consume,
        )

    finally:
        client.close()


if __name__ == "__main__":
    main()


