import asyncio

from aiogram import types
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup

from config import PARSE_MODE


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

async def edit_step(message: types.Message, state: FSMContext, text: str, keyboard=None, msg_id_key="register_msg_id"):
    data = await state.get_data()
    msg_id = data.get(msg_id_key)

    if not msg_id:
        msg = await message.answer(text, reply_markup=keyboard, parse_mode=PARSE_MODE)
        await state.update_data(**{msg_id_key: msg.message_id})
    else:
        await message.bot.edit_message_text(
            text,
            chat_id=message.chat.id,
            message_id=msg_id,
            reply_markup=keyboard,
            parse_mode=PARSE_MODE
        )