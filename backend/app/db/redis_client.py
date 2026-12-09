import redis
from app.config import settings

_redis_client = None


def get_redis_client():
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


def close_redis_client():
    global _redis_client
    if _redis_client:
        _redis_client.close()
        _redis_client = None