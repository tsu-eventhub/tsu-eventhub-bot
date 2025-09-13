import redis
from aiogram import types, Router
from aiogram.fsm.context import FSMContext

from config import REDIS_HOST, REDIS_PORT
from storage.token import delete_tokens

router = Router()
r_access = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=1)
r_refresh = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=2)

@router.callback_query(lambda c: c.data == "menu_logout")
async def logout_callback(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id

    await state.update_data(access_token=None, access_expires_at=0)
    await delete_tokens(user_id)
    await state.clear()

    await callback.message.edit_text(
        "Вы вышли из аккаунта. Чтобы войти снова, используйте /start"
    )
    await callback.answer()
