from llm_rate_limiter.limiters.token_limiter import TokenLimiter

limiter = TokenLimiter(
    tokens_per_minute=10_000,
    burst_capacity=10_000,
)

requests = [1_500, 2_000, 3_000, 4_000]

for request_number, token_count in enumerate(requests, start=1):
    if limiter.allow_tokens(token_count):
        print(f"Request {request_number}: {token_count} tokens allowed")
    else:
        print(f"Request {request_number}: {token_count} tokens rejected")
