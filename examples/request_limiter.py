from llm_rate_limiter.limiters.request_limiter import RequestLimiter

limiter = RequestLimiter(
    requests_per_minute=5,
    burst_capacity=5,
)

for request_number in range(7):
    if limiter.allow_request():
        print(f"Request {request_number + 1}: allowed")
    else:
        print(f"Request {request_number + 1}: rejected")
