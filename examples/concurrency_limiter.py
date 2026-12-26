import time
from concurrent.futures import ThreadPoolExecutor

from llm_rate_limiter.limiters.concurrency_limiter import ConcurrencyLimiter

limiter = ConcurrencyLimiter(max_concurrent_requests=2)


def process_request(request_id: int) -> None:
    if not limiter.acquire():
        print(f"Request {request_id}: rejected (concurrency limit reached)")
        return

    try:
        print(f"Request {request_id}: processing")
        time.sleep(1)
        print(f"Request {request_id}: completed")
    finally:
        limiter.release()


with ThreadPoolExecutor(max_workers=5) as executor:
    futures = [
        executor.submit(process_request, request_id)
        for request_id in range(1, 6)
    ]

    for future in futures:
        future.result()
