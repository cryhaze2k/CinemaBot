from aiogram import Router, F, Bot
from aiogram.types import Message
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
import asyncpg
from . import movie_handlers
from app import keyboards, database as db
from app.states import UserStates
from .movie_handlers import check_subscription_and_send

router = Router()

@router.message(F.text == "🚀 Главное меню")
@router.message(CommandStart(), StateFilter("*"))
async def cmd_start(message: Message, pool: asyncpg.Pool, state: FSMContext):
    await state.clear()
    user = message.from_user
    await db.add_user(pool=pool, user_id=user.id, username=user.username, name=user.full_name)
    await message.answer(
        f"👋 Привет, {user.full_name}!\n\nЧтобы получить фильм, просто отправь мне его код.",
        reply_markup=keyboards.get_main_menu_kb()
    )
    await state.set_state(UserStates.waiting_for_movie_code)

@router.message(F.text == "💬 Связаться с нами")
async def contact_us(message: Message):
    await message.answer("По всем вопросам: @YourAdminUsername")

@router.message(F.text == "🎲 Случайный фильм")
async def random_movie(message: Message, bot: Bot, pool: asyncpg.Pool, state: FSMContext):
    await state.clear()
    await message.answer("Ищу случайный фильм для вас...")
    
    # 1. Получаем ID случайного фильма
    random_id = await db.get_random_movie_id(pool)
    if not random_id:
        await message.answer("В базе пока нет фильмов, чтобы я мог предложить случайный.")
        return
        
    # 2. Получаем ПОЛНЫЕ данные об этом фильме
    movie_data = await db.get_movie_by_id(pool, random_id)
    if not movie_data:
        await message.answer("Не удалось найти данные для случайного фильма.")
        return
        
    # 3. Формируем словарь content_info, как того требует новая версия функции
    content_info = {'type': 'movie', 'data': movie_data}
    
    # 4. Вызываем check_subscription_and_send с правильным количеством аргументов (4)
    await movie_handlers.check_subscription_and_send(message, bot, pool, content_info)