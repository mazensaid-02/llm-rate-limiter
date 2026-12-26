import redis

from llm_rate_limiter.limiters.redis_token_bucket import RedisTokenBucket

client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True,
)

client.ping()

limiter = RedisTokenBucket(
    client=client,
    key="examples:llm-rate-limit:user-123",
    capacity=5,
    refill_rate=1,
)

for request_number in range(1, 8):
    if limiter.consume():
        print(f"Request {request_number}: allowed")
    else:
        print(f"Request {request_number}: rejected")

client.close()
