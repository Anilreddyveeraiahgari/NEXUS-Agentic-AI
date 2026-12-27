from langchain_core.rate_limiters import InMemoryRateLimiter

GROQ_RATE_LIMITER = InMemoryRateLimiter(
    requests_per_second=0.12,
    check_every_n_seconds=0.1,
    max_bucket_size=1
)
