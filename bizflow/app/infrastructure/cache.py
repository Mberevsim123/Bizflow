"""Redis cache abstraction.

Provides caching utilities with explicit invalidation.
Redis is NOT the source of truth for transactional data.
"""
from typing import Any

import redis.asyncio as redis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Global Redis connection pool (initialized on first use)
_redis_pool: redis.Redis | None = None


async def get_redis() -> redis.Redis:
    """Get or create the Redis connection.

    Returns:
        An async Redis client instance.
    """
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = redis.from_url(
            str(settings.redis_url),
            max_connections=settings.redis_pool_size,
            decode_responses=True,
        )
    return _redis_pool


async def close_redis() -> None:
    """Close the Redis connection pool."""
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.close()
        _redis_pool = None


async def cache_get(key: str) -> Any | None:
    """Get a value from cache.

    Args:
        key: The cache key.

    Returns:
        The cached value or None if not found.
    """
    r = await get_redis()
    value = await r.get(key)
    if value is not None:
        logger.debug("cache_hit", key=key)
    return value


async def cache_set(
    key: str,
    value: str,
    ttl_seconds: int = 300,
) -> None:
    """Set a value in cache with TTL.

    Args:
        key: The cache key.
        value: The value to cache.
        ttl_seconds: Time-to-live in seconds (default 5 minutes).
    """
    if ttl_seconds <= 0:
        raise ValueError("Cache TTL must be positive")
    r = await get_redis()
    await r.setex(key, ttl_seconds, value)
    logger.debug("cache_set", key=key, ttl=ttl_seconds)


async def cache_delete(key: str) -> None:
    """Delete a value from cache.

    Args:
        key: The cache key to delete.
    """
    r = await get_redis()
    await r.delete(key)
    logger.debug("cache_delete", key=key)


async def cache_delete_pattern(pattern: str) -> int:
    """Delete all keys matching a pattern.

    Args:
        pattern: Redis key pattern (e.g., "products:*").
    """
    r = await get_redis()
    deleted = 0
    async for key in r.scan_iter(match=pattern, count=500):
        await r.delete(key)
        deleted += 1
    logger.debug("cache_delete_pattern", pattern=pattern, count=deleted)
    return deleted


async def cache_exists(key: str) -> bool:
    """Check if a key exists in cache.

    Args:
        key: The cache key.

    Returns:
        True if the key exists.
    """
    r = await get_redis()
    return bool(await r.exists(key))


def build_cache_key(*parts: str) -> str:
    """Build a cache key from parts.

    Args:
        *parts: Key components to join with colons.

    Returns:
        A colon-separated cache key.
    """
    cleaned = []
    for part in parts:
        value = str(part).strip().replace(" ", "_")
        if not value:
            raise ValueError("Cache key parts cannot be blank")
        cleaned.append(value)
    return ":".join(cleaned)
