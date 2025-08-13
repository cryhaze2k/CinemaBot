import asyncio
import math
from datetime import datetime
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from matplotlib import text

from app import keyboards, database as db
from app.config import ADMIN_IDS
from app.states import (
    MovieManagement, AdManagement, Mailing,
    UserManagement, SettingsManagement, ChannelManagement, SeriesManagement, GenreManagement
)

router = Router()

# =================================================================
# === ГЛАВНОЕ МЕНЮ И ОТМЕНА СОСТОЯНИЙ ==============================
# =================================================================
@router.message(Command("admin"), F.from_user.id.in_(ADMIN_IDS), StateFilter("*"))
async def cmd_admin(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Добро пожаловать в Control Center!", reply_markup=keyboards.get_admin_dashboard())

@router.callback_query(F.data == "admin_dashboard")
async def cq_admin_dashboard(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Добро пожаловать в Control Center!", reply_markup=keyboards.get_admin_dashboard())

# =================================================================
# === УПРАВЛЕНИЕ КОНТЕНТОм (Фильмами) =============================
# =================================================================
@router.callback_query(F.data == "admin_content")
async def cq_admin_content(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("🎬 **Управление контентом**", reply_markup=keyboards.content_menu_kb())

# --- Добавление фильма ---
@router.callback_query(F.data == "add_movie")
async def cq_add_movie_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MovieManagement.add_waiting_for_id)
    await callback.message.edit_text("Шаг 1/5: Введите **уникальный код** фильма:")

@router.message(MovieManagement.add_waiting_for_id)
async def add_movie_id(message: Message, state: FSMContext):
    await state.update_data(movie_id=message.text)
    await state.set_state(MovieManagement.add_waiting_for_title)
    await message.answer("Шаг 2/5: Введите **название** фильма:")

@router.message(MovieManagement.add_waiting_for_title)
async def add_movie_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(MovieManagement.add_waiting_for_description)
    await message.answer("Шаг 3/5: Введите **описание** фильма:")

@router.message(MovieManagement.add_waiting_for_description)
async def add_movie_description(message: Message, state: FSMContext, pool):
    await state.update_data(description=message.text)
    await state.set_state(MovieManagement.choosing_genres)
    
    genres = await db.get_all_genres(pool)
    if not genres:
        await message.answer("В базе нет жанров, пропускаем шаг. Теперь **перешлите сюда пост с фильмом**.")
        await state.set_state(MovieManagement.add_waiting_for_video)
        return

    await state.update_data(selected_genres=[])
    await message.answer(
        "Шаг 4/5: Выберите **жанры** для фильма.",
        reply_markup=keyboards.genre_selection_kb(genres, [])
    )

@router.callback_query(F.data.startswith("select_genre_"), MovieManagement.choosing_genres)
async def cq_select_movie_genre(callback: CallbackQuery, state: FSMContext, pool):
    genre_id = int(callback.data.split("_")[-1])
    data = await state.get_data()
    selected_genres = data.get('selected_genres', [])

    if genre_id in selected_genres:
        selected_genres.remove(genre_id)
    else:
        selected_genres.append(genre_id)
    
    await state.update_data(selected_genres=selected_genres)
    all_genres = await db.get_all_genres(pool)
    await callback.message.edit_reply_markup(reply_markup=keyboards.genre_selection_kb(all_genres, selected_genres))

@router.callback_query(F.data == "done_selecting_genres", MovieManagement.choosing_genres)
async def cq_done_selecting_movie_genres(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MovieManagement.add_waiting_for_video)
    await callback.message.edit_text("Шаг 5/5: Отлично! Теперь **перешлите сюда пост с фильмом**.")

@router.message(MovieManagement.add_waiting_for_video, F.forward_from_chat)
async def add_movie_video(message: Message, state: FSMContext, pool):
    data = await state.get_data()
    
    # 1. Добавляем фильм
    await db.add_movie(
        pool, data['movie_id'], data['title'], data['description'], 
        message.forward_from_chat.id, message.forward_from_message_id
    )
    
    # 2. Привязываем выбранные жанры
    genre_ids = data.get('selected_genres', [])
    if genre_ids:
        await db.link_movie_to_genres(pool, data['movie_id'], genre_ids)

    await state.clear()
    await message.answer(f"✅ Фильм «<b>{data['title']}</b>» успешно добавлен!", reply_markup=keyboards.get_admin_dashboard())

# --- Поиск по ID ---
@router.callback_query(F.data == "find_movie")
async def cq_find_movie_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MovieManagement.find_waiting_for_id)
    await callback.message.edit_text("Введите ID фильма, который хотите найти:")

@router.message(MovieManagement.find_waiting_for_id)
async def find_movie_id(message: Message, state: FSMContext, pool):
    movie = await db.get_movie_by_id(pool, message.text)
    await state.clear()
    if not movie:
        await message.answer("Фильм с таким ID не найден.", reply_markup=keyboards.content_menu_kb())
        return
    text = f"✅ <b>Фильм найден</b>\n\n<b>Название:</b> {movie['title']}\n<b>ID:</b> <code>{movie['id']}</code>\n\n<b>Описание:</b>\n{movie.get('description', 'Не указано')}"
    await message.answer(text, reply_markup=keyboards.content_menu_kb())

# --- Просмотр списка фильмов ---
MOVIES_PER_PAGE = 5
async def format_movie_list_page(pool, page: int):
    total_movies = await db.count_movies(pool)
    if not total_movies: return "В базе данных пока нет фильмов.", keyboards.back_to_main_admin_kb("admin_content")
    total_pages = math.ceil(total_movies / MOVIES_PER_PAGE)
    movies_on_page = await db.get_movies_paginated(pool, page=page + 1, limit=MOVIES_PER_PAGE)
    text = "📋 <b>Список фильмов в базе:</b>\n\n" + "\n".join([f"• <b>{m['title']}</b> (ID: <code>{m['id']}</code>)" for m in movies_on_page])
    return text, keyboards.movie_list_navigation_kb(page, total_pages)

@router.callback_query(F.data.startswith("list_movies_"))
async def cq_list_movies(callback: CallbackQuery, state: FSMContext, pool):
    await state.set_state(MovieManagement.viewing_list)
    page = int(callback.data.split("_")[-1])
    text, keyboard = await format_movie_list_page(pool, page)
    await callback.message.edit_text(text, reply_markup=keyboard)

# --- Редактирование ---
@router.callback_query(F.data == "edit_movie")
async def cq_edit_movie_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MovieManagement.edit_waiting_for_id)
    await callback.message.edit_text("Введите ID фильма, который хотите отредактировать:")

@router.message(MovieManagement.edit_waiting_for_id)
async def edit_movie_id(message: Message, state: FSMContext, pool):
    movie = await db.get_movie_by_id(pool, message.text)
    if not movie:
        await message.answer("Фильм с таким ID не найден. Попробуйте снова.")
        return
    await state.set_state(MovieManagement.edit_chosen_movie)
    await state.update_data(movie_id=movie['id'])
    text = f"Редактирование фильма: <b>{movie['title']}</b>\nID: <code>{movie['id']}</code>\n\n<b>Описание:</b>\n{movie.get('description', 'Не указано')}\n\nЧто вы хотите изменить?"
    await message.answer(text, reply_markup=keyboards.edit_movie_options_kb(movie['id']))

@router.callback_query(F.data.startswith("edit_title_"), MovieManagement.edit_chosen_movie)
async def cq_edit_title_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MovieManagement.edit_waiting_for_new_title)
    await callback.message.edit_text("Введите новое название фильма:")

@router.message(MovieManagement.edit_waiting_for_new_title)
async def process_new_title(message: Message, state: FSMContext, pool):
    data = await state.get_data()
    await db.update_movie_field(pool, data['movie_id'], 'title', message.text)
    await state.clear()
    await message.answer("Название успешно изменено!", reply_markup=keyboards.get_admin_dashboard())

@router.callback_query(F.data.startswith("edit_desc_"), MovieManagement.edit_chosen_movie)
async def cq_edit_desc_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MovieManagement.edit_waiting_for_new_description)
    await callback.message.edit_text("Введите новое описание фильма:")

@router.message(MovieManagement.edit_waiting_for_new_description)
async def process_new_description(message: Message, state: FSMContext, pool):
    data = await state.get_data()
    await db.update_movie_field(pool, data['movie_id'], 'description', message.text)
    await state.clear()
    await message.answer("Описание успешно изменено!", reply_markup=keyboards.get_admin_dashboard())

# --- Удаление ---
@router.callback_query(F.data == "delete_movie")
async def cq_delete_movie_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(MovieManagement.delete_waiting_for_id)
    await callback.message.edit_text("Введите ID фильма, который хотите удалить:")

@router.message(MovieManagement.delete_waiting_for_id)
async def delete_movie_id(message: Message, state: FSMContext, pool):
    movie = await db.get_movie_by_id(pool, message.text)
    if not movie:
        await message.answer("Фильм с таким ID не найден. Попробуйте снова.")
        return
    await state.clear()
    await message.answer(f"Вы уверены, что хотите удалить фильм «<b>{movie['title']}</b>» (<code>{movie['id']}</code>)?\n\nЭто действие необратимо.",
                         reply_markup=keyboards.confirm_delete_kb(movie['id']))

@router.callback_query(F.data.startswith("confirm_delete_"))
async def cq_confirm_delete(callback: CallbackQuery, pool):
    movie_id = callback.data.split("_")[-1]
    await db.delete_movie(pool, movie_id)
    await callback.message.edit_text(f"Фильм с ID <code>{movie_id}</code> успешно удален.", reply_markup=keyboards.get_admin_dashboard())

# =================================================================
# === БЛОК УПРАВЛЕНИЯ РЕКЛАМОЙ (ПОЛНАЯ ВЕРСИЯ) ====================
# =================================================================
@router.callback_query(F.data == "admin_ads")
async def cq_admin_ads(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("📢 **Управление рекламой**", reply_markup=keyboards.ad_management_kb())

# --- Добавление ---
@router.callback_query(F.data == "add_ad")
async def cq_add_ad_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdManagement.waiting_for_ad_text)
    await callback.message.edit_text("Шаг 1/3: Отправьте **текст рекламного объявления**.")

@router.message(AdManagement.waiting_for_ad_text)
async def process_ad_text(message: Message, state: FSMContext):
    await state.update_data(ad_text=message.html_text)
    await state.set_state(AdManagement.choosing_start_date)
    now = datetime.now()
    await message.answer("Шаг 2/3: Выберите **дату начала** показа.", reply_markup=keyboards.create_calendar(now.year, now.month, "add_start"))

# --- Просмотр списка ---
ADS_PER_PAGE = 5
async def format_ad_list_page(pool, page: int):
    total_ads = await db.count_ads(pool)
    if not total_ads: return "В базе нет рекламных постов.", keyboards.back_to_main_admin_kb("admin_ads")
    total_pages = math.ceil(total_ads / ADS_PER_PAGE)
    ads_on_page = await db.get_all_ads_paginated(pool, page=page + 1, limit=ADS_PER_PAGE)
    text = "📋 <b>Список рекламных постов</b> (отправьте ID для управления):\n\n"
    for ad in ads_on_page:
        now_utc = datetime.now().astimezone()
        is_currently_active = ad['is_active'] and ad['start_date'].astimezone() <= now_utc <= ad['end_date'].astimezone()
        status = "🟢 Активен" if is_currently_active else "🔴 Неактивен"
        text += f"🆔 <code>{ad['id']}</code> | {status}\n<b>Текст:</b> <i>{ad['ad_text'][:40].replace('<br>', ' ')}...</i>\n\n"
    return text, keyboards.ad_list_navigation_kb(page, total_pages)

@router.callback_query(F.data.startswith("list_ads_"))
async def cq_list_ads(callback: CallbackQuery, state: FSMContext, pool):
    await state.set_state(AdManagement.list_view)
    page = int(callback.data.split("_")[-1])
    text, keyboard = await format_ad_list_page(pool, page)
    await callback.message.edit_text(text, reply_markup=keyboard)

# --- Управление постом по ID ---
@router.message(AdManagement.list_view, F.text.isdigit())
async def manage_ad_by_id(message: Message, state: FSMContext, pool):
    ad_id = int(message.text)
    ad = await db.get_ad_by_id(pool, ad_id)
    if not ad: return await message.answer("Пост с таким ID не найден.")
    await state.set_state(AdManagement.chosen_ad)
    await state.update_data(ad_id=ad_id)
    text = f"Управление постом ID: <code>{ad_id}</code>\n\n{ad['ad_text']}"
    await message.answer(text, reply_markup=keyboards.ad_manage_options_kb(ad_id, ad['is_active']))

@router.callback_query(F.data.startswith("toggle_ad_"), AdManagement.chosen_ad)
async def cq_toggle_ad(callback: CallbackQuery, pool):
    ad_id = int(callback.data.split("_")[-1])
    await db.toggle_ad_activity(pool, ad_id)
    ad = await db.get_ad_by_id(pool, ad_id)
    await callback.answer(f"Статус изменен на {'Активен' if ad['is_active'] else 'Неактивен'}")
    await callback.message.edit_reply_markup(reply_markup=keyboards.ad_manage_options_kb(ad_id, ad['is_active']))

@router.callback_query(F.data.startswith("edit_ad_text_"), AdManagement.chosen_ad)
async def cq_edit_ad_text(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdManagement.editing_ad_text)
    await callback.message.edit_text("Пришлите новый текст для рекламного поста:")

@router.message(AdManagement.editing_ad_text)
async def process_new_ad_text(message: Message, state: FSMContext, pool):
    data = await state.get_data()
    ad_id = data['ad_id']
    await db.update_ad_text(pool, ad_id, message.html_text)
    await state.set_state(AdManagement.chosen_ad)
    ad = await db.get_ad_by_id(pool, ad_id)
    text = f"Текст рекламы успешно обновлен!\n\nУправление постом ID: <code>{ad_id}</code>\n\n{ad['ad_text']}"
    await message.answer(text, reply_markup=keyboards.ad_manage_options_kb(ad_id, ad['is_active']))

@router.callback_query(F.data.startswith("delete_ad_confirm_"))
async def cq_delete_ad_confirm(callback: CallbackQuery):
    ad_id = int(callback.data.split("_")[-1])
    await callback.message.edit_text(f"Вы уверены, что хотите удалить рекламный пост ID: <code>{ad_id}</code>?", reply_markup=keyboards.confirm_ad_delete_kb(ad_id))

@router.callback_query(F.data.startswith("confirm_delete_ad_"))
async def cq_confirm_delete_ad(callback: CallbackQuery, pool):
    ad_id = int(callback.data.split("_")[-1])
    await db.delete_ad(pool, ad_id)
    await callback.message.edit_text("Рекламный пост успешно удален.", reply_markup=keyboards.ad_management_kb())

@router.callback_query(F.data.startswith("manage_ad_"))
async def cq_back_to_manage_ad(callback: CallbackQuery, state: FSMContext, pool):
    ad_id = int(callback.data.split("_")[-1])
    ad = await db.get_ad_by_id(pool, ad_id)
    text = f"Управление постом ID: <code>{ad_id}</code>\n\n{ad['ad_text']}"
    await callback.message.edit_text(text, reply_markup=keyboards.ad_manage_options_kb(ad_id, ad['is_active']))

# --- Календарь ---
async def process_calendar_selection(callback: CallbackQuery, state: FSMContext, date_str: str, prefix: str, pool):
    data = await state.get_data()
    try: selected_date = datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError: return await callback.answer("Неверный формат даты.", show_alert=True)

    if prefix == "add_start":
        await state.update_data(start_date=date_str)
        await state.set_state(AdManagement.choosing_end_date)
        now = datetime.now()
        await callback.message.edit_text(f"Дата начала: {date_str}. Теперь выберите <b>дату окончания</b>.", reply_markup=keyboards.create_calendar(now.year, now.month, "add_end"))
    elif prefix == "add_end":
        start_date = datetime.strptime(data['start_date'], '%Y-%m-%d')
        if selected_date < start_date: return await callback.answer("Дата окончания не может быть раньше даты начала!", show_alert=True)
        await db.add_new_ad(pool, data['ad_text'], start_date, selected_date)
        await state.clear()
        await callback.message.edit_text("✅ Рекламный пост успешно добавлен!", reply_markup=keyboards.get_admin_dashboard())
    elif prefix in ["edit_start", "edit_end"]:
        ad_id = data['ad_id']
        date_type = 'start_date' if 'start' in prefix else 'end_date'
        await db.update_ad_date(pool, ad_id, date_type, selected_date)
        await state.set_state(AdManagement.chosen_ad)
        ad = await db.get_ad_by_id(pool, ad_id)
        await callback.message.edit_text(f"Дата успешно изменена на {date_str}!", reply_markup=keyboards.ad_manage_options_kb(ad_id, ad['is_active']))

@router.callback_query(F.data.startswith(("add_start", "add_end", "edit_start", "edit_end")))
async def process_calendar_interaction(callback: CallbackQuery, state: FSMContext, pool):
    try:
        prefix, action, params = callback.data.split("_", 2)
    except ValueError: return await callback.answer("Ошибка в данных календаря.")
    
    if action == "nav":
        year, month = map(int, params.split("-"))
        await callback.message.edit_reply_markup(reply_markup=keyboards.create_calendar(year, month, prefix))
    elif action == "day":
        await process_calendar_selection(callback, state, params, prefix, pool)

@router.callback_query(F.data.startswith("edit_ad_start_"))
async def cq_edit_ad_start_date(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdManagement.editing_start_date)
    now = datetime.now()
    await callback.message.edit_text("Выберите новую **дату начала**:", reply_markup=keyboards.create_calendar(now.year, now.month, "edit_start"))

@router.callback_query(F.data.startswith("edit_ad_end_"))
async def cq_edit_ad_end_date(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdManagement.editing_end_date)
    now = datetime.now()
    await callback.message.edit_text("Выберите новую **дату окончания**:", reply_markup=keyboards.create_calendar(now.year, now.month, "edit_end"))
# =================================================================
# === ОСТАЛЬНЫЕ РАЗДЕЛЫ АДМИНКИ ===================================
# =================================================================
@router.callback_query(F.data == "admin_stats")
async def cq_admin_stats(callback: CallbackQuery, pool):
    stats = await db.get_stats(pool)
    text = (f"📊 <b>Статистика бота</b>\n\n👥 Всего пользователей: <b>{stats['total_users']}</b>\n"
            f"🚫 Заблокировано: <b>{stats['blocked_users']}</b>\n⭐ VIP-пользователей: <b>{stats['vip_users']}</b>\n"
            f"🎬 Всего фильмов в базе: <b>{stats['total_movies']}</b>\n📈 Всего запросов к боту: <b>{stats['total_requests']}</b>")
    await callback.message.edit_text(text, reply_markup=keyboards.back_to_main_admin_kb())

# --- Рассылка ---
@router.callback_query(F.data == "admin_mailing")
async def cq_admin_mailing(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Mailing.waiting_for_message)
    await callback.message.edit_text("Введите текст для рассылки.", reply_markup=keyboards.back_to_main_admin_kb())

@router.message(Mailing.waiting_for_message)
async def process_mailing_message(message: Message, state: FSMContext):
    await state.update_data(mailing_text=message.html_text)
    await state.set_state(Mailing.waiting_for_confirmation)
    await message.answer(
        f"Вы собираетесь отправить это сообщение всем пользователям:\n\n---\n{message.html_text}\n---\n\nПодтвердите рассылку.",
        parse_mode="HTML", # Явное указание для предпросмотра
        reply_markup=keyboards.mailing_confirmation_kb()
    )

@router.callback_query(F.data == "cancel_mailing", Mailing.waiting_for_confirmation)
async def cq_cancel_mailing(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("Рассылка отменена.", reply_markup=keyboards.get_admin_dashboard())

@router.callback_query(F.data == "confirm_mailing", Mailing.waiting_for_confirmation)
async def cq_confirm_mailing(callback: CallbackQuery, state: FSMContext, pool, bot: Bot):
    data = await state.get_data()
    text = data.get('mailing_text')
    await state.clear()
    if not text:
        await callback.message.edit_text("Не удалось получить текст для рассылки.", reply_markup=keyboards.get_admin_dashboard())
        return
        
    users = await db.get_all_users(pool)
    await callback.message.edit_text(f"Начинаю рассылку для {len(users)} пользователей...")
    success_count, fail_count = 0, 0
    for user in users:
        try:
            # Явное указание parse_mode при отправке каждому пользователю
            await bot.send_message(user['id'], text, parse_mode="HTML")
            success_count += 1
        except Exception:
            fail_count += 1
        await asyncio.sleep(0.1)
    await callback.message.answer(
        f"✅ Рассылка завершена!\n\nУспешно отправлено: {success_count}\nНе удалось отправить: {fail_count}",
        reply_markup=keyboards.get_admin_dashboard()
    )

# --- Управление пользователями ---
@router.callback_query(F.data == "admin_users")
async def cq_admin_users(callback: CallbackQuery, state: FSMContext):
    await state.set_state(UserManagement.waiting_for_user_id)
    await callback.message.edit_text("Введите ID пользователя для управления:", reply_markup=keyboards.back_to_main_admin_kb())

@router.message(UserManagement.waiting_for_user_id)
async def process_user_id_to_manage(message: Message, state: FSMContext, pool):
    if not message.text.isdigit(): return await message.answer("ID должен быть числом.")
    user_data = await db.get_user(pool, int(message.text))
    if not user_data: return await message.answer("Пользователь с таким ID не найден.")
    await state.clear()
    text = (f"Пользователь: <code>{user_data['id']}</code>\nUsername: @{user_data['username']}\n"
            f"Имя: {user_data['name']}\nЗапросов: {user_data['requests_count']}")
    await message.answer(text, reply_markup=keyboards.user_manage_kb(user_data['id'], user_data['is_blocked'], user_data['is_vip']))

@router.callback_query(F.data.startswith("toggle_block_"))
async def cq_toggle_block(callback: CallbackQuery, pool):
    user_id = int(callback.data.split("_")[-1])
    user_data = await db.get_user(pool, user_id)
    new_status = not user_data['is_blocked']
    await db.set_user_block_status(pool, user_id, new_status)
    await callback.answer(f"Пользователь {'разблокирован' if not new_status else 'заблокирован'}.")
    await callback.message.edit_reply_markup(reply_markup=keyboards.user_manage_kb(user_id, new_status, user_data['is_vip']))

@router.callback_query(F.data.startswith("toggle_vip_"))
async def cq_toggle_vip(callback: CallbackQuery, pool):
    user_id = int(callback.data.split("_")[-1])
    user_data = await db.get_user(pool, user_id)
    new_status = not user_data['is_vip']
    await db.set_user_vip_status(pool, user_id, new_status)
    await callback.answer(f"VIP-статус {'выдан' if new_status else 'забран'}.")
    await callback.message.edit_reply_markup(reply_markup=keyboards.user_manage_kb(user_id, user_data['is_blocked'], new_status))

# --- Управление каналами ---
@router.callback_query(F.data == "admin_channels")
async def cq_admin_channels(callback: CallbackQuery, pool):
    channels = await db.get_active_sponsor_channels(pool)
    text = "📢 **Каналы для обязательной подписки**\n\n" + ("\n".join([f"• <code>{ch['id']}</code> - {ch['url']}" for ch in channels]) if channels else "Список пуст.")
    await callback.message.edit_text(text, reply_markup=keyboards.channels_menu_kb(), disable_web_page_preview=True)

@router.callback_query(F.data == "add_channel")
async def cq_add_channel_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ChannelManagement.add_waiting_for_id)
    await callback.message.edit_text("Введите ID канала:")

@router.message(ChannelManagement.add_waiting_for_id)
async def process_add_channel_id(message: Message, state: FSMContext):
    if not message.text.replace('-', '').isdigit(): return await message.answer("ID должен быть числом.")
    await state.update_data(channel_id=int(message.text))
    await state.set_state(ChannelManagement.add_waiting_for_url)
    await message.answer("Теперь введите полную ссылку на канал (https://t.me/...)")

@router.message(ChannelManagement.add_waiting_for_url, F.text.startswith("http"))
async def process_add_channel_url(message: Message, state: FSMContext, pool):
    data = await state.get_data()
    await db.add_channel(pool, data['channel_id'], message.text)
    await state.clear()
    await message.answer("✅ Канал успешно добавлен!", reply_markup=keyboards.get_admin_dashboard())

@router.callback_query(F.data == "delete_channel")
async def cq_delete_channel_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ChannelManagement.delete_waiting_for_id)
    await callback.message.edit_text("Введите ID канала для удаления:")

@router.message(ChannelManagement.delete_waiting_for_id)
async def process_delete_channel_id(message: Message, state: FSMContext, pool):
    if not message.text.replace('-', '').isdigit(): return await message.answer("ID должен быть числом.")
    await db.delete_channel(pool, int(message.text))
    await state.clear()
    await message.answer("✅ Канал успешно удален!", reply_markup=keyboards.get_admin_dashboard())

# --- Настройки бота ---
@router.callback_query(F.data == "admin_settings")
async def cq_admin_settings(callback: CallbackQuery, pool):
    sub_check = await db.get_setting(pool, 'subscription_check_enabled') == 'true'
    maint_mode = await db.get_setting(pool, 'maintenance_mode_enabled') == 'true'
    ad_freq = await db.get_setting(pool, 'ad_frequency')
    text = (f"⚙️ <b>Настройки бота</b>\n\nПроверка подписки: <b>{'Вкл' if sub_check else 'Выкл'}</b>\n"
            f"Режим обслуживания: <b>{'Вкл' if maint_mode else 'Выкл'}</b>\n"
            f"Частота рекламы: <b>каждый {ad_freq}-й запрос</b>")
    await callback.message.edit_text(text, reply_markup=keyboards.settings_menu_kb(sub_check, maint_mode))

@router.callback_query(F.data.startswith("toggle_"))
async def cq_toggle_settings(callback: CallbackQuery, pool):
    setting_map = {"toggle_sub_check": "subscription_check_enabled", "toggle_maint_mode": "maintenance_mode_enabled"}
    if key := setting_map.get(callback.data):
        current_val = await db.get_setting(pool, key) == 'true'
        await db.update_setting(pool, key, str(not current_val).lower())
        await callback.answer("Настройка изменена!")
        await cq_admin_settings(callback, pool)

@router.callback_query(F.data == "change_ad_freq")
async def cq_change_ad_freq(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsManagement.waiting_for_new_ad_frequency)
    await callback.message.edit_text("Введите новую частоту показа рекламы (число, 0 - отключить).")

@router.message(SettingsManagement.waiting_for_new_ad_frequency)
async def process_new_ad_freq(message: Message, state: FSMContext, pool):
    if not message.text.isdigit(): return await message.answer("Нужно ввести число.")
    await db.update_setting(pool, 'ad_frequency', message.text)
    await state.clear()
    await message.answer("Частота рекламы успешно изменена!", reply_markup=keyboards.get_admin_dashboard())

# --- УПРАВЛЕНИЕ СЕРИАЛАМИ (ИСПРАВЛЕННАЯ ВЕРСИЯ) ---

@router.callback_query(F.data == "add_series")
async def cq_add_series_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SeriesManagement.add_waiting_for_id)
    await callback.message.edit_text("Шаг 1/5: Введите **уникальный код** сериала (например, `bridgerton`):")

@router.message(SeriesManagement.add_waiting_for_id)
async def add_series_id(message: Message, state: FSMContext, pool):
    series_id = message.text.strip()
    # Проверяем, не занят ли ID фильмом или другим сериалом
    if await db.is_content_id_exists(pool, series_id):
        await message.answer(f"❌ Код `{series_id}` уже используется. Введите другой.")
        return

    await state.update_data(series_id=series_id)
    await state.set_state(SeriesManagement.add_waiting_for_title)
    await message.answer("Шаг 2/5: Введите **название** сериала:")

@router.message(SeriesManagement.add_waiting_for_title)
async def add_series_title(message: Message, state: FSMContext):
    await state.update_data(series_title=message.text)
    await state.set_state(SeriesManagement.add_waiting_for_description)
    await message.answer("Шаг 3/5: Введите **описание** для сериала:")

@router.message(SeriesManagement.add_waiting_for_description)
async def add_series_description(message: Message, state: FSMContext, pool):
    await state.update_data(series_description=message.text)
    await state.set_state(SeriesManagement.choosing_genres)
    
    genres = await db.get_all_genres(pool)
    if not genres:
        # Если жанров нет, пропускаем этот шаг
        await message.answer("В базе нет ни одного жанра. Пропускаем этот шаг.")
        # Имитируем нажатие кнопки "Готово" без жанров
        await process_done_selecting_genres(message, state, pool)
        return

    await state.update_data(selected_genres=[])
    await message.answer(
        "Шаг 4/5: Выберите **жанры** для сериала. Вы можете выбрать несколько.",
        reply_markup=keyboards.genre_selection_kb(genres, [])
    )

@router.callback_query(F.data.startswith("select_genre_"), SeriesManagement.choosing_genres)
async def cq_select_series_genre(callback: CallbackQuery, state: FSMContext, pool):
    genre_id = int(callback.data.split("_")[-1])
    data = await state.get_data()
    selected_genres = data.get('selected_genres', [])

    if genre_id in selected_genres:
        selected_genres.remove(genre_id)
    else:
        selected_genres.append(genre_id)
    
    await state.update_data(selected_genres=selected_genres)
    all_genres = await db.get_all_genres(pool)
    await callback.message.edit_reply_markup(reply_markup=keyboards.genre_selection_kb(all_genres, selected_genres))

# Этот обработчик может быть вызван как сообщением (если нет жанров), так и колбэком
async def process_done_selecting_genres(message_or_callback: Message | CallbackQuery, state: FSMContext, pool):
    data = await state.get_data()
    
    # Создаем сериал в БД
    series_id = await db.add_series(pool, data['series_id'], data['series_title'], data['series_description'])
    
    # Привязываем жанры
    genre_ids = data.get('selected_genres', [])
    if genre_ids:
        await db.link_series_to_genres(pool, series_id, genre_ids)

    await state.set_state(SeriesManagement.add_waiting_for_season_number)
    
    text_to_send = (
        f"✅ Сериал «<b>{data['series_title']}</b>» (код: `{series_id}`) успешно создан.\n\n"
        "Шаг 5/5: Теперь введите **номер первого сезона** (например, 1)."
    )

    if isinstance(message_or_callback, CallbackQuery):
        await message_or_callback.message.edit_text(text_to_send)
    else:
        await message_or_callback.answer(text_to_send)

@router.callback_query(F.data == "done_selecting_genres", SeriesManagement.choosing_genres)
async def cq_done_selecting_genres(callback: CallbackQuery, state: FSMContext, pool):
    await process_done_selecting_genres(callback, state, pool)

# =================================================================
# === УПРАВЛЕНИЕ ЖАНРАМИ ==========================================
# =================================================================

@router.callback_query(F.data == "admin_genres")
async def cq_admin_genres(callback: CallbackQuery, pool):
    # Просто вызываем вспомогательную функцию
    await callback.message.delete() # Удаляем старое сообщение
    await show_genre_list(callback.message, pool)
    
    await callback.message.edit_text(text, reply_markup=keyboards.genre_management_kb())

# --- Добавление жанра ---
@router.callback_query(F.data == "add_genre")
async def cq_add_genre_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(GenreManagement.add_waiting_for_name)
    await callback.message.edit_text("Введите название нового жанра:")

@router.message(GenreManagement.add_waiting_for_name)
async def process_add_genre_name(message: Message, state: FSMContext, pool):
    genre_name = message.text.strip()
    await db.add_genre(pool, genre_name)
    await state.clear()
    await message.answer(f"✅ Жанр «{genre_name}» успешно добавлен.")
    
    # Просто вызываем нашу новую функцию, чтобы показать обновленный список
    await show_genre_list(message, pool)


# --- Удаление жанра ---
@router.callback_query(F.data == "delete_genre")
async def cq_delete_genre_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(GenreManagement.delete_waiting_for_id)
    await callback.message.edit_text("Введите ID жанра, который хотите удалить:")

@router.message(GenreManagement.delete_waiting_for_id, F.text.isdigit())
async def process_delete_genre_id(message: Message, state: FSMContext, pool):
    genre_id = int(message.text)
    genre = await db.get_genre_by_id(pool, genre_id)
    if not genre:
        await message.answer("❌ Жанр с таким ID не найден. Попробуйте снова.")
        return

    await db.delete_genre(pool, genre_id)
    await state.clear()
    await message.answer(f"✅ Жанр «{genre['name']}» успешно удален.")
    
    # И здесь тоже просто вызываем нашу новую функцию
    await show_genre_list(message, pool)

async def show_genre_list(message: Message, pool):
    """Получает жанры и отправляет сообщение со списком и клавиатурой управления."""
    genres = await db.get_all_genres_with_count(pool)
    if not genres:
        text = "В базе пока нет ни одного жанра."
    else:
        text = "📋 **Список жанров:**\n\n"
        text += "\n".join([f"• {g['name']} (ID: `{g['id']}`) - ед. контента: {g['content_count']}" for g in genres])
    
    await message.answer(text, reply_markup=keyboards.genre_management_kb())

@router.message(SeriesManagement.add_waiting_for_season_number, F.text.isdigit())
async def add_season_number(message: Message, state: FSMContext, pool):
    """
    Этот обработчик ловит номер сезона, который ввел админ.
    """
    season_number = int(message.text)
    data = await state.get_data()
    series_id = data['series_id']
    
    # Создаем сезон в базе данных
    season_id = await db.add_season(pool, series_id, season_number)
    # Сохраняем ID сезона и сбрасываем счетчик серий на 1
    await state.update_data(season_id=season_id, episode_number=1) 
    
    # Меняем состояние и просим прислать первую серию
    await state.set_state(SeriesManagement.add_waiting_for_episode)
    await message.answer(
        f"✅ Сезон {season_number} добавлен.\n\n"
        "Теперь **перешлите сюда сообщение с 1-й серией** этого сезона."
    )

@router.message(SeriesManagement.add_waiting_for_episode, F.forward_from_chat)
async def add_episode_video(message: Message, state: FSMContext, pool):
    """
    Этот обработчик ловит пересланное сообщение с серией.
    """
    data = await state.get_data()
    season_id = data['season_id']
    episode_num = data.get('episode_number', 1)
    
    # Добавляем серию в базу данных
    await db.add_episode(
        pool=pool,
        season_id=season_id,
        episode_number=episode_num,
        channel_id=message.forward_from_chat.id,
        message_id=message.forward_from_message_id
    )
    
    # Готовимся к следующей серии, увеличивая счетчик
    await state.update_data(episode_number=episode_num + 1)
    
    await message.answer(
        f"✅ Серия {episode_num} добавлена.\n\n"
        f"➡️ **Чтобы добавить следующую серию ({episode_num + 1}), просто перешлите ее сюда.**\n\n"
        "Или используйте кнопки, чтобы добавить другой сезон или завершить.",
        reply_markup=keyboards.InlineKeyboardBuilder()
            .button(text="➕ Добавить другой сезон", callback_data="add_another_season")
            .button(text="✅ Завершить", callback_data="admin_dashboard")
            .adjust(1).as_markup()
    )

@router.callback_query(F.data == "add_another_season", SeriesManagement.add_waiting_for_episode)
async def cq_add_another_season(callback: CallbackQuery, state: FSMContext):
    """
    Этот обработчик срабатывает на кнопку "Добавить другой сезон".
    """
    await state.set_state(SeriesManagement.add_waiting_for_season_number)
    await callback.message.edit_text("Введите **номер следующего сезона**:")