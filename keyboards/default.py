from aiogram import Router, types

router = Router()

main_menu = types.InlineKeyboardMarkup(
    inline_keyboard=[
        [
            types.InlineKeyboardButton(text="📅 События", callback_data="menu_events"),
            types.InlineKeyboardButton(text="👤 Профиль", callback_data="menu_profile")
        ],
        [
            types.InlineKeyboardButton(text="🚪 Выйти из аккаунта", callback_data="menu_logout")
        ]
    ]
)
