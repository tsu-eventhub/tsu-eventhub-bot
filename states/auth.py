import re
import asyncio
from aiogram import types, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from email_validator import validate_email, EmailNotValidError

from keyboards.default import main_menu
from services.api import register, get_companies

router = Router()

class RegisterState(StatesGroup):
    name = State()
    email = State()
    password = State()
    role = State()
    telegram_username = State()
    company_id = State()

PASSWORD_REGEX = r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}$"
ROLE_MAP = {
    "STUDENT": "Студент",
    "MANAGER": "Менеджер",
    "DEAN": "Декан"
}
PARSE_MODE = "HTML"

async def delete_sensitive_msg(message: types.Message):
    try:
        await message.delete()
    except TelegramBadRequest:
        pass

async def answer_and_delete(message: types.Message, text: str, delay: int = 5):
    msg = await message.answer(text, parse_mode=PARSE_MODE)
    await asyncio.sleep(delay)
    try:
        await msg.delete()
    except TelegramBadRequest:
        pass

async def edit_step(message: types.Message, state: FSMContext, text: str, keyboard: InlineKeyboardMarkup=None):
    data = await state.get_data()
    msg_id = data.get("register_msg_id")

    if not msg_id:
        msg = await message.answer(text, reply_markup=keyboard, parse_mode=PARSE_MODE)
        await state.update_data(register_msg_id=msg.message_id)
    else:
        await message.bot.edit_message_text(
            text,
            chat_id=message.chat.id,
            message_id=msg_id,
            reply_markup=keyboard,
            parse_mode=PARSE_MODE
        )



@router.message(Command("register"))
async def cmd_register(message: types.Message, state: FSMContext):
    msg = await message.answer("Введите ваше <b>имя</b>", parse_mode=PARSE_MODE)
    await state.update_data(register_msg_id=msg.message_id)
    await state.set_state(RegisterState.name)

@router.message(StateFilter(RegisterState.name))
async def process_name(message: types.Message, state: FSMContext):
    if not message.text.strip():
        await delete_sensitive_msg(message)
        await answer_and_delete(message, "<b>Имя</b> не может быть пустым. Попробуйте снова")
        return
    await state.update_data(name=message.text.strip())
    await delete_sensitive_msg(message)
    await edit_step(message, state, "Введите ваш <b>email</b>")
    await state.set_state(RegisterState.email)

@router.message(StateFilter(RegisterState.email))
async def process_email(message: types.Message, state: FSMContext):
    await delete_sensitive_msg(message)
    try:
        v = validate_email(message.text.strip())
        email = v.normalized
    except EmailNotValidError:
        await answer_and_delete(message, "Некорректный <b>email</b>. Попробуйте снова")
        return
    await state.update_data(email=email)
    await edit_step(message, state, "Введите <b>пароль (минимум 8 символов, буквы и цифры)</b>")
    await state.set_state(RegisterState.password)

@router.message(StateFilter(RegisterState.password))
async def process_password(message: types.Message, state: FSMContext):
    await delete_sensitive_msg(message)
    if not re.match(PASSWORD_REGEX, message.text):
        await answer_and_delete(
            message,
            "<b>Пароль</b> должен быть минимум 8 символов, включать хотя бы одну букву и одну цифру. Попробуйте снова"
        )
        return
    await state.update_data(password=message.text)

    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"role_{key}")]
        for key, label in ROLE_MAP.items()
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await edit_step(message, state, "Выберите вашу <b>роль</b>", keyboard)
    await state.set_state(RegisterState.role)

@router.callback_query(lambda c: c.data.startswith("role_"), StateFilter(RegisterState.role))
async def choose_role(callback: types.CallbackQuery, state: FSMContext):
    role = callback.data.split("_", 1)[1]
    await state.update_data(role=role)

    if role == "MANAGER":
        await edit_step(callback.message, state, "Введите ваш Telegram <b>username (обязательно, начиная с @)</b>:")
    elif role == "STUDENT":
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="Да", callback_data="tg_yes"),
                    InlineKeyboardButton(text="Нет", callback_data="tg_no")
                ]
            ]
        )
        await edit_step(
            callback.message,
            state,
            "Хотите привязать Telegram? Или введите <b>username вручную (начиная с @)</b>",
            keyboard
        )
    else:
        await proceed_after_telegram(callback.message, state)
        return
    await state.set_state(RegisterState.telegram_username)
    await callback.answer()

@router.message(StateFilter(RegisterState.telegram_username))
async def manual_telegram_input(message: types.Message, state: FSMContext):
    await delete_sensitive_msg(message)
    text = message.text.strip()
    if re.match(r"^@[A-Za-z0-9_]{1,64}$", text):
        await state.update_data(telegram_username=text)
        await proceed_after_telegram(message, state)
    else:
        await answer_and_delete(
            message,
            "Некорректный формат <b>username</b>. Попробуйте снова или используйте кнопки Да/Нет."
        )

@router.callback_query(lambda c: c.data in ["tg_yes", "tg_no"], StateFilter(RegisterState.telegram_username))
async def process_telegram_buttons(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == "tg_yes":
        username = callback.from_user.username
        if not username:
            await answer_and_delete(
                callback.message,
                "Не удалось получить ваш Telegram <b>username</b>. Введите его вручную, начиная с @"
            )
            return
        username = f"@{username}" if not username.startswith("@") else username
    else:
        username = None

    await state.update_data(telegram_username=username)
    await proceed_after_telegram(callback.message, state)
    await callback.answer()

async def show_companies(message: types.Message, state: FSMContext, page: int = 0, size: int = 5):
    data = get_companies(page=page, size=size)
    companies = data["content"]

    if not companies:
        await edit_step(message, state, "Список компаний пуст. Свяжитесь с деканатом.")
        await state.clear()
        return

    buttons = [
        [InlineKeyboardButton(text=c["name"], callback_data=f"company_{c['id']}")]
        for c in companies
    ]

    nav_buttons = []
    if not data["first"]:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page_{page-1}"))
    if not data["last"]:
        nav_buttons.append(InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"page_{page+1}"))
    if nav_buttons:
        buttons.append(nav_buttons)

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await edit_step(message, state, "Выберите <b>компанию</b>", keyboard)
    await state.update_data(current_page=page)

@router.callback_query(lambda c: c.data.startswith("page_"), StateFilter(RegisterState.company_id))
async def paginate_companies(callback: types.CallbackQuery, state: FSMContext):
    page = int(callback.data.split("_", 1)[1])
    await show_companies(callback.message, state, page=page, size=5)
    await callback.answer()

async def proceed_after_telegram(message: types.Message, state: FSMContext):
    data = await state.get_data()

    if data["role"] == "MANAGER":
        await show_companies(message, state, page=0, size=5)
        await state.set_state(RegisterState.company_id)
    else:
        try:
            result = register(
                name=data["name"],
                email=data["email"],
                password=data["password"],
                role=data["role"],
                telegram_username=data.get("telegram_username"),
                company_id=None
            )
            access_token = result.get("accessToken")
            await state.update_data(access_token=access_token)

            await edit_step(message, state, "Регистрация успешна! Вы вошли в систему.")
            await message.answer("Главное меню:", reply_markup=main_menu)
        except ValueError as e:
            await answer_and_delete(message, f"🚫 {e}")
        await state.clear()

@router.callback_query(lambda c: c.data.startswith("company_"), StateFilter(RegisterState.company_id))
async def choose_company(callback: types.CallbackQuery, state: FSMContext):
    company_id = callback.data.split("_", 1)[1]
    data = await state.get_data()

    try:
        result = register(
            name=data["name"],
            email=data["email"],
            password=data["password"],
            role=data["role"],
            telegram_username=data.get("telegram_username"),
            company_id=company_id
        )

        access_token = result.get("accessToken")
        await state.update_data(access_token=access_token)
        
        await edit_step(callback.message, state, "Регистрация успешна! Вы вошли в систему.")
        await callback.message.answer("Главное меню:", reply_markup=main_menu)
    except ValueError as e:
        await answer_and_delete(callback.message, f"🚫 {e}")

    await state.clear()
