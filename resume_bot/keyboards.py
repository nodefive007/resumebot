from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Начать анализ 🚀")],
            [KeyboardButton(text="Мои лимиты 📊")]
        ],
        resize_keyboard=True
    )
    return kb

def cancel_kb() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Отмена ❌")]
        ],
        resize_keyboard=True
    )
    return kb

def after_analysis_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Сгенерировать cover letter отдельно 📝", callback_data="gen_cover_letter")],
            [InlineKeyboardButton(text="Новый анализ 🔄", callback_data="new_analysis")],
            [InlineKeyboardButton(text="Оформить подписку 💳", callback_data="buy_premium")],
            [InlineKeyboardButton(text="Сохранить как PDF 📥", callback_data="save_pdf")]
        ]
    )
    return kb

def premium_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Оформить подписку (100 Stars) ⭐", callback_data="buy_premium")]
        ]
    )
    return kb
