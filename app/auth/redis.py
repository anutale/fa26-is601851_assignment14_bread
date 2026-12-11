# app/auth/redis.py
import time
from typing import Optional

_blacklist: dict[str, float] = {}


async def get_redis() -> Optional[object]:
    """Redis is optional; this app uses an in-memory blacklist fallback."""
    return None


async def add_to_blacklist(jti: str, exp: int):
    """Add a token's JTI to the blacklist"""
    _blacklist[jti] = time.monotonic() + exp


async def is_blacklisted(jti: str) -> bool:
    """Check if a token's JTI is blacklisted"""
    expires_at = _blacklist.get(jti)
    if expires_at is None:
        return False
    if expires_at <= time.monotonic():
        del _blacklist[jti]
        return False
    return True