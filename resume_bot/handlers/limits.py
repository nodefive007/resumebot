from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, LabeledPrice, PreCheckoutQuery
from database import get_user, set_premium
from keyboards import premium_kb

router = Router()

@router.message(F.text == "Мои лимиты 📊")
async def show_limits(message: Message):
    user = await get_user(message.from_user.id)
    if not user:
        return await message.answer("Вас нет в базе, введите /start")
    
    import datetime
    if user['premium_until']:
        try:
            premium_until = datetime.datetime.fromisoformat(user['premium_until'])
            if datetime.datetime.now() < premium_until:
                return await message.answer(f"✨ У вас активна **Подписка** до {premium_until.strftime('%d.%m.%Y')}!\nВы можете проводить анализ без ограничений.", parse_mode="Markdown")
        except:
            pass
            
    if user['is_premium']:
        return await message.answer("✨ У вас активирована **Подписка**!\nВы можете проводить анализ без ограничений.", parse_mode="Markdown")
        
    import aiosqlite
    from database import DB_PATH
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM analyses WHERE user_id = ?", (message.from_user.id,)) as cursor:
            count = await cursor.fetchone()
            used = count[0]
            
    remaining = max(0, 2 - used)
    
    await message.answer(f"📊 Доступно бесплатных анализов: {remaining} из 2\n"
                         f"Использовано: {used}", reply_markup=premium_kb() if remaining == 0 else premium_kb())

@router.callback_query(F.data == "buy_premium")
async def buy_premium_handler(callback: CallbackQuery, bot: Bot):
    await callback.answer()
    
    prices = [LabeledPrice(label="Подписка на 1 месяц", amount=100)] # 100 Telegram Stars

    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title="Подписка на 1 месяц 🚀",
        description="Откройте неограниченный анализ резюме и создание сопроводительных писем на 1 месяц.",
        payload="premium_access_100",
        provider_token="", # Оставляем пустым для Stars
        currency="XTR",
        prices=prices,
        reply_markup=None # Optional, can use standard inline keyboard or default Pay button
    )

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@router.message(F.successful_payment)
async def successful_payment_handler(message: Message, bot: Bot):
    user_id = message.from_user.id
    
    # Активация премиума для пользователя
    await set_premium(
        user_id=user_id, 
        username=message.from_user.username, 
        first_name=message.from_user.first_name
    )
    
    await message.answer("🎉 Поздравляем! Оплата прошла успешно. Подписка активирована!")
    
    # Уведомление администратора (owner) о покупке
    ADMIN_ID = 337932167
    try:
        await bot.send_message(
            ADMIN_ID, 
            f"💰 Пользователь @{message.from_user.username or message.from_user.first_name} "
            f"(ID: {user_id}) купил подписку за 100 ⭐️!"
        )
    except:
        pass
