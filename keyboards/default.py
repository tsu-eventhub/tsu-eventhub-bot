from aiogram import Router
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

router = Router()

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📅 События"), KeyboardButton(text="👤 Профиль")]
    ],
    resize_keyboard=True
)
