import asyncio
import logging
import asyncpg
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from app import config
from app.handlers import user_handlers, admin_handlers, movie_handlers

async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s")

    try:
        pool = await asyncpg.create_pool(dsn=config.DATABASE_URL)
        logging.info("Успешное подключение к базе данных PostgreSQL.")
    except Exception as e:
        logging.error(f"Ошибка подключения к базе данных: {e}")
        return

    storage = MemoryStorage()

    # Правильная инициализация с parse_mode по умолчанию
    default_properties = DefaultBotProperties(parse_mode="HTML")
    bot = Bot(token=config.BOT_TOKEN, default=default_properties)
    
    dp = Dispatcher(storage=storage)

    dp['pool'] = pool

    dp.include_router(admin_handlers.router)
    dp.include_router(user_handlers.router)
    dp.include_router(movie_handlers.router)

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        logging.info("Бот запускается в режиме опроса...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await pool.close()
        await bot.session.close()
        logging.info("Соединение с БД и сессия бота закрыты.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен вручную.")