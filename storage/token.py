import redis.asyncio as redis
from config import REDIS_HOST, REDIS_PORT, ACCESS_EXPIRES_IN, REFRESH_EXPIRES_IN
from services.api import refresh_access_token

r_access = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=1)
r_refresh = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=2)

async def get_access_token(user_id: int) -> str | None:
    access_key = f"user:{user_id}:access"
    access = await r_access.get(access_key)
    if access:
        return access.decode()

    refresh_key = f"user:{user_id}:refresh"
    refresh = await r_refresh.get(refresh_key)
    if not refresh:
        return None

    new_access, new_refresh = await refresh_access_token(refresh.decode())
    await r_access.setex(access_key, ACCESS_EXPIRES_IN, new_access)
    await r_refresh.setex(refresh_key, REFRESH_EXPIRES_IN, new_refresh)
    return new_access

async def save_tokens(user_id: int, access_token: str, refresh_token: str):
    access_key = f"user:{user_id}:access"
    refresh_key = f"user:{user_id}:refresh"
    await r_access.setex(access_key, ACCESS_EXPIRES_IN, access_token)
    await r_refresh.setex(refresh_key, REFRESH_EXPIRES_IN, refresh_token)

async def delete_tokens(user_id: int):
    access_key = f"user:{user_id}:access"
    refresh_key = f"user:{user_id}:refresh"
    await r_access.delete(access_key)
    await r_refresh.delete(refresh_key)
