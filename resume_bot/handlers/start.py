from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiosqlite import Error as SQLiteError
import database
from keyboards import main_menu_kb

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    user = message.from_user
    await database.get_or_create_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name
    )
    await message.answer(
        "Я помогу тебе улучшить резюме и написать сопроводительное письмо "
        "с помощью специализированного ИИ.\n\n"
        "Нажми «Начать анализ» чтобы приступить!",
        reply_markup=main_menu_kb()
    )

@router.message(F.text == "Отмена ❌")
async def cmd_cancel(message: Message, state):
    from aiogram.fsm.context import FSMContext
    if type(state) is FSMContext:
        await state.clear()
    await message.answer("Действие отменено.", reply_markup=main_menu_kb())
