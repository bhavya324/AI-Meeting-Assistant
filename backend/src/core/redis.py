"""
Redis connection management and utilities.

Provides Redis connection pool, session cache, rate limiting,
and pub/sub helpers for WebSocket event broadcasting.
"""

import json
from typing import Any, Optional

import redis.asyncio as aioredis

from src.core.config import get_settings

settings = get_settings()

redis_pool: Optional[aioredis.Redis] = None
redis_cache: Optional[aioredis.Redis] = None
redis_rate_limit: Optional[aioredis.Redis] = None


async def init_redis() -> None:
    """Initialize Redis connection pools for all databases."""
    global redis_pool, redis_cache, redis_rate_limit

    redis_pool = aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
        max_connections=50,
    )
    redis_cache = aioredis.from_url(
        f"redis://{settings.redis_host}:{settings.redis_port}/{settings.redis_cache_db}",
        encoding="utf-8",
        decode_responses=True,
        max_connections=20,
    )
    redis_rate_limit = aioredis.from_url(
        f"redis://{settings.redis_host}:{settings.redis_port}/{settings.redis_rate_limit_db}",
        encoding="utf-8",
        decode_responses=True,
        max_connections=20,
    )


async def close_redis() -> None:
    """Close all Redis connections on shutdown."""
    global redis_pool, redis_cache, redis_rate_limit

    if redis_pool:
        await redis_pool.close()
    if redis_cache:
        await redis_cache.close()
    if redis_rate_limit:
        await redis_rate_limit.close()


def get_redis() -> aioredis.Redis:
    """Return the main Redis connection for ARQ and general use."""
    if redis_pool is None:
        raise RuntimeError("Redis not initialized. Call init_redis() first.")
    return redis_pool


def get_redis_cache() -> aioredis.Redis:
    """Return the Redis connection for session/data caching."""
    if redis_cache is None:
        raise RuntimeError("Redis cache not initialized. Call init_redis() first.")
    return redis_cache


def get_redis_rate_limit() -> aioredis.Redis:
    """Return the Redis connection for rate limiting."""
    if redis_rate_limit is None:
        raise RuntimeError("Redis rate limit not initialized. Call init_redis() first.")
    return redis_rate_limit


async def check_rate_limit(key: str) -> bool:
    """
    Check if a request should be rate-limited using a sliding window.

    Returns True if the request is within the rate limit, False if exceeded.
    Uses a Redis sorted set with timestamps for precise sliding window counting.
    """
    import time

    rl = get_redis_rate_limit()
    now = time.time()
    window_start = now - settings.rate_limit_window_seconds
    pipeline = rl.pipeline()
    pipeline.zremrangebyscore(key, 0, window_start)
    pipeline.zcard(key)
    pipeline.zadd(key, {str(now): now})
    pipeline.expire(key, settings.rate_limit_window_seconds)
    results = await pipeline.execute()
    request_count = results[1]
    return request_count < settings.rate_limit_requests


async def cache_set(key: str, value: Any, ttl: int = 3600) -> None:
    """Set a value in Redis cache with TTL."""
    cache = get_redis_cache()
    serialized = json.dumps(value) if not isinstance(value, str) else value
    await cache.set(key, serialized, ex=ttl)


async def cache_get(key: str) -> Optional[Any]:
    """Get a value from Redis cache, returns None if not found."""
    cache = get_redis_cache()
    value = await cache.get(key)
    if value is None:
        return None
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return value


async def cache_delete(key: str) -> None:
    """Delete a value from Redis cache."""
    cache = get_redis_cache()
    await cache.delete(key)


async def publish_event(channel: str, event: dict) -> None:
    """Publish an event to a Redis pub/sub channel for WebSocket broadcasting."""
    r = get_redis()
    await r.publish(channel, json.dumps(event))


async def set_meeting_status(meeting_id: str, status: str) -> None:
    """Update meeting status in Redis for real-time tracking."""
    await cache_set(f"meeting:status:{meeting_id}", status, ttl=86400)


async def get_meeting_status(meeting_id: str) -> Optional[str]:
    """Get current meeting status from Redis."""
    return await cache_get(f"meeting:status:{meeting_id}")
