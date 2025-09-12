import redis

from config import REDIS_HOST, REDIS_PORT, REDIS_DB
from services.api import refresh_access_token

r_access = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=1)
r_refresh = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB)

async def get_access_token(user_id: int):
    access_key = f"user:{user_id}:access"
    access = r_access.get(access_key)

    if access:
        return access.decode()
    
    refresh_key = f"user:{user_id}:refresh"
    refresh = r_refresh.get(refresh_key)
    if not refresh:
        return None

    new_access, expires_in = await refresh_access_token(refresh.decode())
    await r_access.setex(access_key, expires_in, new_access)
    return new_access

def save_access_token(user_id: int, access_token: str, expires_in: int):
    key = f"user:{user_id}:access"
    r_access.setex(key, expires_in, access_token)