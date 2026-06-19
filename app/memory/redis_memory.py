from typing import Optional
import redis.asyncio as aioredis
from langchain_community.chat_message_histories import RedisChatMessageHistory
from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


def get_redis_url() -> str:
    s = get_settings()
    if s.redis_password:
        return f"redis://:{s.redis_password}@{s.redis_host}:{s.redis_port}/{s.redis_db}"
    return f"redis://{s.redis_host}:{s.redis_port}/{s.redis_db}"


def get_session_history(session_id: str) -> RedisChatMessageHistory:
    """Return a LangChain-compatible Redis-backed chat history for a session."""
    settings = get_settings()
    return RedisChatMessageHistory(
        session_id=session_id,
        url=get_redis_url(),
        ttl=settings.redis_ttl,
        key_prefix="weather_agent:chat:",
    )


class RedisMemoryManager:
    """Low-level manager for session metadata stored in Redis."""

    def __init__(self) -> None:
        settings = get_settings()
        self._redis = aioredis.from_url(
            get_redis_url(),
            decode_responses=True,
        )
        self._ttl = settings.redis_ttl

    async def save_context(self, session_id: str, key: str, value: str) -> None:
        meta_key = f"weather_agent:meta:{session_id}:{key}"
        await self._redis.setex(meta_key, self._ttl, value)

    async def get_context(self, session_id: str, key: str) -> Optional[str]:
        meta_key = f"weather_agent:meta:{session_id}:{key}"
        return await self._redis.get(meta_key)

    async def clear_session(self, session_id: str) -> None:
        pattern = f"weather_agent:*:{session_id}*"
        keys = await self._redis.keys(pattern)
        if keys:
            await self._redis.delete(*keys)

    async def ping(self) -> bool:
        try:
            return await self._redis.ping()
        except Exception:
            return False

    async def close(self) -> None:
        await self._redis.aclose()
