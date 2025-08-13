# Файл: main.py

import asyncio
import logging
import asyncpg
import uvicorn
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from app import config
from app.handlers import user_handlers, admin_handlers, movie_handlers
from app.web_admin.web_main import app as web_app

async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s")

    # --- Создаем подключение к БД ОДИН РАЗ ---
    try:
        pool = await asyncpg.create_pool(dsn=config.DATABASE_URL)
        logging.info("Успешное подключение к базе данных PostgreSQL.")
    except Exception as e:
        logging.error(f"Ошибка подключения к базе данных: {e}")
        return

    # --- Настраиваем бота ---
    storage = MemoryStorage()
    default_properties = DefaultBotProperties(parse_mode="HTML")
    bot = Bot(token=config.BOT_TOKEN, default=default_properties)
    dp = Dispatcher(storage=storage)

    # Передаем пул соединений в хендлеры бота
    dp['pool'] = pool
    dp.include_router(admin_handlers.router)
    dp.include_router(user_handlers.router)
    dp.include_router(movie_handlers.router)

    # --- Настраиваем веб-сервер Uvicorn ---
    # Передаем тот же самый пул соединений в FastAPI приложение
    web_app.state.pool = pool
    
    # Конфигурируем Uvicorn для программного запуска
    uvicorn_config = uvicorn.Config(
        app=web_app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
    server = uvicorn.Server(uvicorn_config)

    # --- Запускаем бота и веб-сервер одновременно ---
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        logging.info("Запускаю бота и веб-сервер...")
        
        await asyncio.gather(
            dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types()),
            server.serve()
        )
    finally:
        await pool.close()
        await bot.session.close()
        logging.info("Соединение с БД и сессия бота закрыты.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот и сервер остановлены вручную.")