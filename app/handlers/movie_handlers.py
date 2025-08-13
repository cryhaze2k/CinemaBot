# В movie_handlers.py

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest
import asyncpg

from app import database as db
from app import keyboards # Добавляем импорт клавиатур
from app.config import ADMIN_IDS
from app.states import UserStates

router = Router()


async def check_subscription_and_send(message_or_callback: Message | CallbackQuery, bot: Bot, pool: asyncpg.Pool, content_info: dict):
    """
    Универсальная функция для проверки подписки и отправки ЛЮБОГО контента (фильм или эпизод).
    """
    user_id = message_or_callback.from_user.id
    user_data = await db.get_user(pool, user_id)
    
    # --- БЛОК ПРОВЕРКИ ПОДПИСКИ (остается без изменений) ---
    if not user_data.get('is_vip'):
        # ... (здесь ваш код проверки подписки на каналы)
        # Если подписка не пройдена, нужно вернуть `return`
        pass # У вас здесь должен быть ваш код

    # --- БЛОК ОТПРАВКИ КОНТЕНТА ---
    try:
        if isinstance(message_or_callback, CallbackQuery):
            await message_or_callback.answer("Отлично! Отправляю...")
        
        content_type = content_info['type']
        content_data = content_info['data']

        # Копируем сообщение с контентом
        await bot.copy_message(
            chat_id=user_id, 
            from_chat_id=content_data['source_channel_id'], 
            message_id=content_data['source_message_id']
        )
        
        # Отправляем подпись, если это фильм
        if content_type == 'movie':
            caption_text = f"<b>{content_data['title']}</b>\n\n{content_data.get('description', 'Описание отсутствует.')}"
            await bot.send_message(chat_id=user_id, text=caption_text)

        await db.update_user_requests(pool, user_id)
        
        # ... (здесь ваш код для показа рекламы)

    except Exception as e:
        print(f"Ошибка доставки контента: {e}")
        error_text = "Не удалось доставить контент. Возможно, он был удален или бот потерял доступ."
        if isinstance(message_or_callback, CallbackQuery):
            await message_or_callback.answer(error_text, show_alert=True)
        else:
            await message_or_callback.answer(error_text)

@router.message(UserStates.waiting_for_movie_code, F.text)
async def handle_content_id(message: Message, bot: Bot, pool: asyncpg.Pool, state: FSMContext):
    """
    Обрабатывает введенный пользователем код, ищет и фильм, и сериал.
    """
    await state.clear()
    content_id = message.text.strip()
    
    # Используем нашу новую универсальную функцию
    content_result = await db.get_content_by_id(pool, content_id)

    if not content_result:
        await message.answer("🤷‍♂️ Контент с таким кодом не найден. Проверьте правильность кода.")
        return

    content_type = content_result['type']
    content_data = content_result['data']

    if content_type == 'movie':
        # Если это фильм, сразу отправляем его
        await check_subscription_and_send(message, bot, pool, content_result)
    
    elif content_type == 'series':
        # Если это сериал, показываем сезоны
        seasons = await db.get_seasons_by_series_id(pool, content_data['id'])
        if not seasons:
            await message.answer("У этого сериала пока нет сезонов.")
            return
        
        await message.answer(
            f"Вы выбрали сериал: <b>{content_data['title']}</b>\n\nВыберите сезон:",
            reply_markup=keyboards.seasons_kb(seasons, content_data['id'])
        )

@router.callback_query(F.data.startswith("view_season_"))
async def cq_view_season(callback: CallbackQuery, pool: asyncpg.Pool):
    """ Показывает эпизоды для выбранного сезона """
    season_id = int(callback.data.split("_")[-1])
    episodes = await db.get_episodes_by_season_id(pool, season_id)

    if not episodes:
        await callback.answer("В этом сезоне пока нет серий.", show_alert=True)
        return

    await callback.message.edit_text(
        "Выберите серию:",
        reply_markup=keyboards.episodes_kb(episodes, season_id)
    )

@router.callback_query(F.data.startswith("get_episode_"))
async def cq_get_episode(callback: CallbackQuery, bot: Bot, pool: asyncpg.Pool):
    """ Отправляет выбранный эпизод пользователю """
    episode_id = int(callback.data.split("_")[-1])
    episode_data = await db.get_episode_by_id(pool, episode_id)

    if not episode_data:
        await callback.answer("Не удалось найти эту серию.", show_alert=True)
        return
    
    # Собираем информацию для отправки и вызываем универсальную функцию
    content_info = {'type': 'episode', 'data': episode_data}
    await check_subscription_and_send(callback, bot, pool, content_info)