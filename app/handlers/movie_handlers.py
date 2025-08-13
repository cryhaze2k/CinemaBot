from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest
import asyncpg

from app import database as db
from app.config import ADMIN_IDS
from app.states import UserStates

router = Router()

async def check_subscription_and_send(message_or_callback: Message | CallbackQuery, bot: Bot, pool: asyncpg.Pool, user_id: int, movie_id: str):
    """
    Вспомогательная функция для проверки подписки и отправки фильма.
    """
    user_data = await db.get_user(pool, user_id)
    if not user_data or user_data.get('is_blocked'):
        error_text = "Произошла ошибка с вашим профилем."
        if isinstance(message_or_callback, CallbackQuery): await message_or_callback.answer(error_text, show_alert=True)
        else: await message_or_callback.answer(error_text)
        return

    movie_data = await db.get_movie_by_id(pool, movie_id)
    if not movie_data:
        error_text = "Фильм с таким кодом не найден."
        if isinstance(message_or_callback, CallbackQuery): await message_or_callback.answer("Фильм не найден.", show_alert=True)
        else: await message_or_callback.answer(error_text)
        return

    # --- БЛОК ПРОВЕРКИ ПОДПИСКИ ---
    if not user_data.get('is_vip'):
        setting_value = await db.get_setting(pool, 'subscription_check_enabled')
        subscription_check_enabled = setting_value != 'false'

        if subscription_check_enabled:
            active_channels = await db.get_active_sponsor_channels(pool)
            if active_channels:
                not_subscribed_to = []
                for channel in active_channels:
                    try:
                        member = await bot.get_chat_member(chat_id=channel['id'], user_id=user_id)
                        if member.status not in ['member', 'administrator', 'creator']:
                            not_subscribed_to.append(channel)
                    except TelegramBadRequest as e:
                        print(f"Ошибка проверки подписки на канал {channel['id']}: {e}")
                        not_subscribed_to.append(channel)
                    except Exception as e:
                        print(f"Неизвестная ошибка проверки подписки на {channel['id']}: {e}")
                        not_subscribed_to.append(channel)

                if not_subscribed_to:
                    kb = InlineKeyboardBuilder()
                    for i, channel in enumerate(not_subscribed_to, 1):
                        kb.button(text=f"Канал спонсора №{i}", url=channel['url'])
                    kb.button(text="✅ Я подписался, проверить", callback_data=f"recheck_sub_{movie_id}")
                    kb.adjust(1)
                    text = "Для получения фильма необходимо подписаться на каналы наших спонсоров:"
                    try:
                        if isinstance(message_or_callback, CallbackQuery):
                            await message_or_callback.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="HTML")
                        else:
                            await message_or_callback.answer(text, reply_markup=kb.as_markup(), parse_mode="HTML")
                    except TelegramBadRequest:
                        if isinstance(message_or_callback, CallbackQuery):
                            await message_or_callback.answer("Вы всё ещё не подписаны на все каналы.", show_alert=True)
                    return

    try:
        if isinstance(message_or_callback, CallbackQuery):
            await message_or_callback.answer("Отлично! Отправляю фильм...")
            await message_or_callback.message.delete()
        
        await bot.copy_message(chat_id=user_id, from_chat_id=movie_data['source_channel_id'], message_id=movie_data['source_message_id'])
        caption_text = f"<b>{movie_data['title']}</b>\n\n{movie_data.get('description', 'Описание отсутствует.')}"
        await bot.send_message(chat_id=user_id, text=caption_text, parse_mode="HTML")
        
        await db.update_user_requests(pool, user_id)
        if not user_data.get('is_vip'):
            requests_count = user_data.get('requests_count', 0) + 1
            ad_freq_str = await db.get_setting(pool, 'ad_frequency')
            ad_freq = int(ad_freq_str) if ad_freq_str and ad_freq_str.isdigit() else 0
            if ad_freq > 0 and requests_count % ad_freq == 0:
                active_ad = await db.get_active_ad(pool)
                if active_ad:
                    await bot.send_message(user_id, active_ad['ad_text'], parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка доставки контента: {e}")
        error_text = "Не удалось доставить фильм. Возможно, он был удален или бот потерял доступ."
        if isinstance(message_or_callback, CallbackQuery): await message_or_callback.answer("Не удалось доставить фильм.", show_alert=True)
        else: await message_or_callback.answer(error_text)

@router.message(UserStates.waiting_for_movie_code, F.text)
async def handle_movie_id(message: Message, bot: Bot, pool: asyncpg.Pool, state: FSMContext):
    await state.clear()
    setting_value = await db.get_setting(pool, 'maintenance_mode_enabled')
    maintenance_mode = setting_value == 'true'
    if maintenance_mode and message.from_user.id not in ADMIN_IDS:
        await message.answer("Бот находится на техническом обслуживании. Попробуйте позже.")
        return
    await check_subscription_and_send(message, bot, pool, message.from_user.id, message.text.strip())

@router.callback_query(F.data.startswith("recheck_sub_"))
async def recheck_subscription_handler(callback: CallbackQuery, bot: Bot, pool: asyncpg.Pool):
    movie_id = callback.data.split("_")[-1]
    await check_subscription_and_send(callback, bot, pool, callback.from_user.id, movie_id)