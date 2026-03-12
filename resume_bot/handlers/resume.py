from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from states import ResumeFlow
from keyboards import cancel_kb, after_analysis_kb, premium_kb, main_menu_kb
from database import check_limits_and_increment, save_analysis
from utils.pdf_extract import extract_text_from_pdf
from utils.yandex_gpt import ask_yandex_gpt
from utils.prompts import SYSTEM_PROMPT_ANALYSIS, SYSTEM_PROMPT_COVER_LETTER
from config import MAX_PDF_SIZE_MB

router = Router()

@router.message(F.text == "Начать анализ 🚀")
@router.callback_query(F.data == "new_analysis")
async def start_analysis(update, state: FSMContext):
    user_id = update.from_user.id
    message = update if isinstance(update, Message) else update.message
    
    # Check limit first (before incrementing, increment will happen when actually analyzing)
    from database import check_limits
    can_analyze = await check_limits(user_id)
    if not can_analyze:
        await message.answer(
            "⚠️ Вы исчерпали лимит бесплатных анализов (2 из 2).\n"
            "Купите подписку для продолжения.",
            reply_markup=premium_kb()
        )
        if isinstance(update, CallbackQuery):
            await update.answer()
        return

    await state.set_state(ResumeFlow.waiting_resume)
    msg = "Пожалуйста, отправь свое резюме текстом или в формате PDF (не более 5 МБ)."
    if isinstance(update, CallbackQuery):
        await update.message.answer(msg, reply_markup=cancel_kb())
        await update.answer()
    else:
        await message.answer(msg, reply_markup=cancel_kb())

@router.message(ResumeFlow.waiting_resume, F.document)
async def resume_document_handler(message: Message, state: FSMContext, bot: Bot):
    doc = message.document
    if doc.file_size and doc.file_size > MAX_PDF_SIZE_MB * 1024 * 1024:
        return await message.answer(f"Файл слишком большой. Максимальный размер - {MAX_PDF_SIZE_MB} МБ.")
    
    if not doc.file_name.lower().endswith('.pdf'):
        return await message.answer("Пожалуйста, загрузите резюме в формате PDF или отправьте текстом.")
    
    msg = await message.answer("Извлекаю текст из PDF...")
    try:
        file = await bot.get_file(doc.file_id)
        file_bytes = await bot.download_file(file.file_path)
        text = await extract_text_from_pdf(file_bytes.read())
        
        if not text:
            return await msg.edit_text("Не удалось извлечь текст из PDF. Попробуйте отправить резюме текстом.")
        
        await state.update_data(resume_text=text)
        await msg.delete()
        await state.set_state(ResumeFlow.waiting_vacancy)
        await message.answer(
            "Резюме получено! ✅\n\n"
            "Теперь отправь текст вакансии (копипаст) или укажи её описание.", 
            reply_markup=cancel_kb()
        )
    except Exception as e:
        await msg.edit_text("Произошла ошибка при загрузке документа.")

@router.message(ResumeFlow.waiting_resume, F.text)
async def resume_text_handler(message: Message, state: FSMContext):
    if message.text == "Отмена ❌":
        return
    await state.update_data(resume_text=message.text)
    await state.set_state(ResumeFlow.waiting_vacancy)
    await message.answer(
        "Резюме получено! ✅\n\n"
        "Теперь отправь текст вакансии (копипаст) или её описание.", 
        reply_markup=cancel_kb()
    )

@router.message(ResumeFlow.waiting_vacancy, F.text)
async def vacancy_handler(message: Message, state: FSMContext):
    if message.text == "Отмена ❌":
        return
    await state.update_data(vacancy_text=message.text)
    await process_analysis(message, state)

async def process_analysis(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    # Final check and increment limit
    if not await check_limits_and_increment(user_id):
        await message.answer("⚠️ Вы исчерпали лимит бесплатных анализов.", reply_markup=premium_kb())
        await state.clear()
        return

    data = await state.get_data()
    resume_text = data.get("resume_text")
    vacancy_text = data.get("vacancy_text")
    
    await state.set_state(ResumeFlow.processing)
    wait_msg = await message.answer(
        "⏳ Анализирую... это может занять 30–90 секунд.\nНейросеть думает...",
        reply_markup=main_menu_kb()
    )
    
    prompt_text = f"Резюме:\n{resume_text}\n\nВакансия:\n{vacancy_text}"
    result = await ask_yandex_gpt(SYSTEM_PROMPT_ANALYSIS, prompt_text)
    
    # Save to db
    await save_analysis(
        user_id=user_id,
        resume_text=resume_text,
        vacancy_text=vacancy_text,
        result_text=result,
        tokens_used=0 # Will need an estimate or usage from API response
    )
    
    # Splitting message if perfectly over 4096 is handled vaguely, aiogram splits by default in 3, here simple check
    if len(result) > 4050:
        parts = [result[i:i+4000] for i in range(0, len(result), 4000)]
        for part in parts[:-1]:
            await message.answer(part)
        await wait_msg.delete()
        await message.answer(parts[-1], reply_markup=after_analysis_kb())
    else:
        await wait_msg.delete()
        await message.answer(result, reply_markup=after_analysis_kb())
    
    await state.clear()

@router.callback_query(F.data == "gen_cover_letter")
async def generate_cl_handler(callback: CallbackQuery):
    # Retrieve the last analysis (mocking here without state -> get from DB ideally)
    # Simple workaround: read last analysis from DB
    from database import DB_PATH
    import aiosqlite
    user_id = callback.from_user.id
    
    await callback.message.answer("📝 Пишу идеальный Cover Letter...")
    await callback.answer()
    
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT resume_text, vacancy_text FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT 1", 
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if not row:
                await callback.message.answer("Не найдено данных для генерации. Начните анализ заново.")
                return
            resume_text, vacancy_text = row['resume_text'], row['vacancy_text']
            
    prompt_text = f"Резюме:\n{resume_text}\n\nВакансия:\n{vacancy_text}"
    result = await ask_yandex_gpt(SYSTEM_PROMPT_COVER_LETTER, prompt_text)
    await callback.message.answer(result)

@router.callback_query(F.data == "save_pdf")
async def save_pdf_handler(callback: CallbackQuery):
    await callback.answer("⏳ Сохранение PDF... (Ожидает реализации)", show_alert=True)
