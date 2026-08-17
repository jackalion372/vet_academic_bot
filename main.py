import os
import asyncio
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher

from config import BOT_TOKEN, ADMIN_CHAT_ID
from database import init_db
from handlers import router

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

async def handle_health_check(request):
    return web.Response(text="OK - Academic & Vet Bot is running 24/7")

async def start_health_server():
    port = int(os.environ.get("PORT", 8080))
    app = web.Application()
    app.router.add_get("/", handle_health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"🌐 Render Health Check Server started on port {port}")

async def main():
    logger.info("🚀 SQLite bazasi initsializatsiya qilinmoqda...")
    await init_db()
    
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        logger.error("❌ BOT_TOKEN sozlanmagan! Iltimos, .env faylida bot tokeningizni ko'rsating.")
        return

    logger.info(f"🔑 Admin Chat ID: {ADMIN_CHAT_ID}")
    logger.info("🤖 Telegram GPT Bot polling rejimida ishga tushmoqda...")

    # Start health server for Render Web Service compatibility
    await start_health_server()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    # Clear any old n8n webhooks so polling works cleanly
    logger.info("🧹 Eski n8n webhook o'chirilmoqda...")
    await bot.delete_webhook(drop_pending_updates=True)

    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"❌ Bot ishlashida xatolik: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Tizim to'xtatildi.")
