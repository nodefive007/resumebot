import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from database import init_db

# Handlers
from handlers import start, resume, limits

from aiohttp import web

async def health_check(request):
    return web.Response(text="OK")

async def main():
    logging.basicConfig(level=logging.INFO)
    
    if not BOT_TOKEN:
        logging.error("No BOT_TOKEN provided in .env")
        return

    # Inicijalizacija baze podataka
    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # Include routers
    dp.include_router(start.router)
    dp.include_router(limits.router)
    dp.include_router(resume.router)

    # Health check server
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    
    logging.info("Starting health check server on port 8080...")
    await site.start()

    logging.info("Starting bot...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

