from aiogram import types, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from email_validator import validate_email, EmailNotValidError

from config import EXPIRES_IN
from keyboards.default import main_menu
from services.api import login
from states.register import PARSE_MODE
from storage.token import save_access_token
from utils.messages import delete_sensitive_msg, answer_and_delete, edit_step

router = Router()

class LoginState(StatesGroup):
    email = State()
    password = State()


@router.message(Command("login"))
async def cmd_login(message: types.Message, state: FSMContext):
    msg = await message.answer("Введите ваш <b>email</b>", parse_mode=PARSE_MODE)
    await state.update_data(login_msg_id=msg.message_id)
    await state.set_state(LoginState.email)


@router.message(StateFilter(LoginState.email))
async def process_login_email(message: types.Message, state: FSMContext):
    await delete_sensitive_msg(message)
    try:
        v = validate_email(message.text.strip())
        email = v.normalized
    except EmailNotValidError:
        await answer_and_delete(message, "Некорректный <b>email</b>. Попробуйте снова")
        return
    await state.update_data(login_email=email)
    await edit_step(message, state, "Введите ваш <b>пароль</b>", msg_id_key="login_msg_id")
    await state.set_state(LoginState.password)


@router.message(StateFilter(LoginState.password))
async def process_login_password(message: types.Message, state: FSMContext):
    await delete_sensitive_msg(message)
    password = message.text.strip()

    data = await state.get_data()
    email = data.get("login_email")

    try:
        result = login(
            email=email,
            password=password
        )
        access_token = result.get("accessToken")
        save_access_token(user_id=message.from_user.id, access_token=access_token, expires_in=EXPIRES_IN)

        await edit_step(message, state, "Вход успешен! Вы в системе.", msg_id_key="login_msg_id")
        await message.answer("Главное меню:", reply_markup=main_menu)
    except ValueError as e:
        await answer_and_delete(message, f"🚫 {e}")
        return

    await state.clear()
