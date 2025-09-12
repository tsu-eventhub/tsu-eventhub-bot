import time
import redis
from aiogram.fsm.context import FSMContext

from config import REDIS_HOST, REDIS_PORT, REDIS_DB
from services.api import refresh_access_token

r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB)

async def get_access_token(state: FSMContext, user_id: int):
    data = await state.get_data()
    access_token = data.get("access_token")
    expires_at = data.get("access_expires_at", 0)

    now = time.time()
    if access_token and expires_at - 30 > now:
        return access_token
    
    refresh_token = r.get(f"user:{user_id}:refresh")
    if not refresh_token:
        return None
    
    new_access, expires_in = await refresh_access_token(refresh_token.decode())
    await state.update_data(
        access_token=new_access,
        access_expires_at=now + expires_in
    )
    return new_access