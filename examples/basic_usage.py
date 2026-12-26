from llm_rate_limiter.limiters.concurrency_limiter import ConcurrencyLimiter
from llm_rate_limiter.limiters.request_limiter import RequestLimiter
from llm_rate_limiter.limiters.token_limiter import TokenLimiter

request_limiter = RequestLimiter(requests_per_minute=60)
token_limiter = TokenLimiter(tokens_per_minute=100_000)
concurrency_limiter = ConcurrencyLimiter(max_concurrent_requests=10)


if request_limiter.allow_request():
    print("Request allowed")
else:
    print("Request limit exceeded")


if token_limiter.allow_tokens(1_500):
    print("Token consumption allowed")
else:
    print("Token limit exceeded")


if concurrency_limiter.acquire():
    try:
        print("Concurrent operation allowed")
    finally:
        concurrency_limiter.release()
else:
    print("Concurrency limit reached")
