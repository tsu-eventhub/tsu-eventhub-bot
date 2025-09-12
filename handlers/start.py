from aiogram import types, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from keyboards.default import main_menu
from states import register, login
from storage.token import get_access_token

router = Router()

start_menu = types.InlineKeyboardMarkup(
    inline_keyboard=[
        [
            types.InlineKeyboardButton(text="📝 Регистрация", callback_data="start_register"),
            types.InlineKeyboardButton(text="🔑 Войти", callback_data="start_login")
        ]
    ]
)

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    token = await get_access_token(user_id)
    
    if token:
        await message.answer("Главное меню:", reply_markup=main_menu)
        return
    
    await message.answer("Привет! Выберите действие:", reply_markup=start_menu)

@router.callback_query(lambda c: c.data == "start_register")
async def start_register_callback(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await register.cmd_register(callback.message, state)
    await callback.answer()

@router.callback_query(lambda c: c.data == "start_login")
async def start_login_callback(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await login.cmd_login(callback.message, state)
    await callback.answer()
