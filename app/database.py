import asyncpg
from typing import Optional, List
from datetime import datetime

# --- Пользователи ---
async def add_user(pool: asyncpg.Pool, user_id: int, username: str, name: str):
    await pool.execute("INSERT INTO users (id, username, name) VALUES ($1, $2, $3) ON CONFLICT (id) DO NOTHING", user_id, username, name)

async def get_user(pool: asyncpg.Pool, user_id: int) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT * FROM users WHERE id = $1", user_id)

async def get_all_users(pool: asyncpg.Pool) -> list:
    """
    Возвращает список всех пользователей со всеми необходимыми для админки полями.
    """
    # Эта версия запрашивает все необходимые поля: is_blocked и is_vip
    return await pool.fetch(
        "SELECT id, username, name, is_blocked, is_vip FROM users ORDER BY registration_date DESC"
    )

async def update_user_requests(pool: asyncpg.Pool, user_id: int):
    await pool.execute("UPDATE users SET requests_count = requests_count + 1 WHERE id = $1", user_id)

async def set_user_block_status(pool: asyncpg.Pool, user_id: int, is_blocked: bool):
    await pool.execute("UPDATE users SET is_blocked = $1 WHERE id = $2", is_blocked, user_id)

async def set_user_vip_status(pool: asyncpg.Pool, user_id: int, is_vip: bool):
    await pool.execute("UPDATE users SET is_vip = $1 WHERE id = $2", is_vip, user_id)

# --- Фильмы ---
async def add_movie(pool: asyncpg.Pool, movie_id: str, title: str, description: str, channel_id: int, message_id: int):
    sql = "INSERT INTO movies (id, title, description, source_channel_id, source_message_id) VALUES ($1, $2, $3, $4, $5) ON CONFLICT (id) DO UPDATE SET title = EXCLUDED.title, description = EXCLUDED.description, source_channel_id = EXCLUDED.source_channel_id, source_message_id = EXCLUDED.source_message_id;"
    await pool.execute(sql, movie_id, title, description, channel_id, message_id)

async def get_movie_by_id(pool: asyncpg.Pool, movie_id: str) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT * FROM movies WHERE id = $1", movie_id)

async def update_movie_field(pool: asyncpg.Pool, movie_id: str, field: str, value: str):
    if field not in ['title', 'description']: raise ValueError("Invalid field name for update")
    await pool.execute(f"UPDATE movies SET {field} = $1 WHERE id = $2", value, movie_id)

async def delete_movie(pool: asyncpg.Pool, movie_id: str):
    await pool.execute("DELETE FROM movies WHERE id = $1", movie_id)

async def get_movies_paginated(pool: asyncpg.Pool, page: int = 1, limit: int = 5) -> List[asyncpg.Record]:
    offset = (page - 1) * limit
    return await pool.fetch("SELECT id, title FROM movies ORDER BY title LIMIT $1 OFFSET $2", limit, offset)

async def count_movies(pool: asyncpg.Pool) -> int:
    return await pool.fetchval("SELECT COUNT(*) FROM movies") or 0

async def get_random_movie_id(pool: asyncpg.Pool) -> Optional[str]:
    return await pool.fetchval("SELECT id FROM movies ORDER BY RANDOM() LIMIT 1")

# --- Реклама ---
async def add_new_ad(pool: asyncpg.Pool, ad_text: str, start_date: datetime, end_date: datetime):
    await pool.execute("INSERT INTO ads (ad_text, start_date, end_date) VALUES ($1, $2, $3)", ad_text, start_date, end_date)

async def get_active_ad(pool: asyncpg.Pool) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT ad_text FROM ads WHERE is_active = TRUE AND NOW() BETWEEN start_date AND end_date ORDER BY RANDOM() LIMIT 1;")

async def get_all_ads_paginated(pool: asyncpg.Pool, page: int = 1, limit: int = 5) -> List[asyncpg.Record]:
    offset = (page - 1) * limit
    return await pool.fetch("SELECT id, ad_text, start_date, end_date, is_active FROM ads ORDER BY created_at DESC LIMIT $1 OFFSET $2", limit, offset)

async def count_ads(pool: asyncpg.Pool) -> int:
    return await pool.fetchval("SELECT COUNT(*) FROM ads") or 0

async def get_ad_by_id(pool: asyncpg.Pool, ad_id: int) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT * FROM ads WHERE id = $1", ad_id)

async def update_ad_text(pool: asyncpg.Pool, ad_id: int, ad_text: str):
    await pool.execute("UPDATE ads SET ad_text = $1 WHERE id = $2", ad_text, ad_id)

async def update_ad_date(pool: asyncpg.Pool, ad_id: int, date_type: str, new_date: datetime):
    if date_type not in ['start_date', 'end_date']: raise ValueError("Invalid date_type")
    await pool.execute(f"UPDATE ads SET {date_type} = $1 WHERE id = $2", new_date, ad_id)

async def delete_ad(pool: asyncpg.Pool, ad_id: int):
    await pool.execute("DELETE FROM ads WHERE id = $1", ad_id)

async def toggle_ad_activity(pool: asyncpg.Pool, ad_id: int):
    await pool.execute("UPDATE ads SET is_active = NOT is_active WHERE id = $1", ad_id)

# --- Каналы ---
async def add_channel(pool: asyncpg.Pool, channel_id: int, url: str):
    await pool.execute("INSERT INTO channels (id, url) VALUES ($1, $2) ON CONFLICT (id) DO UPDATE SET url = EXCLUDED.url", channel_id, url)

async def delete_channel(pool: asyncpg.Pool, channel_id: int):
    await pool.execute("DELETE FROM channels WHERE id = $1", channel_id)

async def get_active_sponsor_channels(pool: asyncpg.Pool) -> List[asyncpg.Record]:
    return await pool.fetch("SELECT * FROM channels WHERE is_active = TRUE")

# --- Настройки ---
async def get_setting(pool: asyncpg.Pool, key: str) -> Optional[str]:
    record = await pool.fetchrow("SELECT setting_value FROM bot_settings WHERE setting_key = $1", key)
    return record['setting_value'] if record else None

async def update_setting(pool: asyncpg.Pool, key: str, value: str):
    await pool.execute("INSERT INTO bot_settings (setting_key, setting_value) VALUES ($1, $2) ON CONFLICT (setting_key) DO UPDATE SET setting_value = $2", key, value)

# --- Статистика ---
async def get_stats(pool: asyncpg.Pool) -> dict:
    total_users = await pool.fetchval("SELECT COUNT(*) FROM users")
    blocked_users = await pool.fetchval("SELECT COUNT(*) FROM users WHERE is_blocked = TRUE")
    vip_users = await pool.fetchval("SELECT COUNT(*) FROM users WHERE is_vip = TRUE")
    total_movies = await pool.fetchval("SELECT COUNT(*) FROM movies")
    total_requests = await pool.fetchval("SELECT SUM(requests_count) FROM users")
    return {"total_users": total_users or 0, "blocked_users": blocked_users or 0, "vip_users": vip_users or 0, "total_movies": total_movies or 0, "total_requests": total_requests or 0}

# --- Жанры ---
async def add_genre(pool: asyncpg.Pool, name: str):
    await pool.execute("INSERT INTO genres (name) VALUES ($1) ON CONFLICT (name) DO NOTHING", name)

async def get_all_genres(pool: asyncpg.Pool) -> List[asyncpg.Record]:
    return await pool.fetch("SELECT * FROM genres ORDER BY name")

async def delete_genre(pool: asyncpg.Pool, genre_id: int):
    await pool.execute("DELETE FROM genres WHERE id = $1", genre_id)

# --- Сериалы ---
async def add_series(pool: asyncpg.Pool, series_id: str, title: str, description: str) -> str:
    # Теперь мы вставляем series_id, а не получаем его
    sql = "INSERT INTO series (id, title, description) VALUES ($1, $2, $3) RETURNING id"
    return await pool.fetchval(sql, series_id, title, description)

async def link_series_to_genres(pool: asyncpg.Pool, series_id: str, genre_ids: list):
    # Сначала удаляем старые связи на случай редактирования
    await pool.execute("DELETE FROM series_genres WHERE series_id = $1", series_id)
    # Вставляем новые
    if genre_ids:
        await pool.executemany("INSERT INTO series_genres (series_id, genre_id) VALUES ($1, $2)", [(series_id, genre_id) for genre_id in genre_ids])

    # Добавьте эту функцию для проверки уникальности ID
async def is_content_id_exists(pool: asyncpg.Pool, content_id: str) -> bool:
    movie_exists = await pool.fetchval("SELECT EXISTS(SELECT 1 FROM movies WHERE id = $1)", content_id)
    series_exists = await pool.fetchval("SELECT EXISTS(SELECT 1 FROM series WHERE id = $1)", content_id)
    return movie_exists or series_exists

async def add_season(pool: asyncpg.Pool, series_id: int, season_number: int) -> int:
    return await pool.fetchval("INSERT INTO seasons (series_id, season_number) VALUES ($1, $2) ON CONFLICT (series_id, season_number) DO UPDATE SET series_id = EXCLUDED.series_id RETURNING id", series_id, season_number)

async def add_episode(pool: asyncpg.Pool, season_id: int, episode_number: int, channel_id: int, message_id: int):
    sql = "INSERT INTO episodes (season_id, episode_number, source_channel_id, source_message_id) VALUES ($1, $2, $3, $4) ON CONFLICT (season_id, episode_number) DO UPDATE SET source_channel_id = EXCLUDED.source_channel_id, source_message_id = EXCLUDED.source_message_id"
    await pool.execute(sql, season_id, episode_number, channel_id, message_id)

async def get_seasons_by_series_id(pool: asyncpg.Pool, series_id: int) -> List[asyncpg.Record]:
    return await pool.fetch("SELECT * FROM seasons WHERE series_id = $1 ORDER BY season_number", series_id)

async def get_episodes_by_season_id(pool: asyncpg.Pool, season_id: int) -> List[asyncpg.Record]:
    return await pool.fetch("SELECT * FROM episodes WHERE season_id = $1 ORDER BY episode_number", season_id)

async def get_series_by_id(pool: asyncpg.Pool, series_id: int) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT * FROM series WHERE id = $1", series_id)

async def get_episode_by_id(pool: asyncpg.Pool, episode_id: int) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT * FROM episodes WHERE id = $1", episode_id)

async def get_genre_by_id(pool: asyncpg.Pool, genre_id: int) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT * FROM genres WHERE id = $1", genre_id)

async def get_all_genres_with_count(pool: asyncpg.Pool) -> List[asyncpg.Record]:
    # Запрос для подсчета, сколько фильмов и сериалов в каждом жанре
    query = """
    SELECT g.id, g.name, 
           (SELECT COUNT(*) FROM movie_genres mg WHERE mg.genre_id = g.id) + 
           (SELECT COUNT(*) FROM series_genres sg WHERE sg.genre_id = g.id) as content_count
    FROM genres g
    ORDER BY g.name;
    """
    return await pool.fetch(query)

async def link_movie_to_genres(pool: asyncpg.Pool, movie_id: str, genre_ids: list):
    # Сначала удаляем старые связи на случай редактирования
    await pool.execute("DELETE FROM movie_genres WHERE movie_id = $1", movie_id)
    # Вставляем новые
    if genre_ids:
        await pool.executemany("INSERT INTO movie_genres (movie_id, genre_id) VALUES ($1, $2)", [(movie_id, genre_id) for genre_id in genre_ids])

async def get_content_by_id(pool: asyncpg.Pool, content_id: str) -> Optional[dict]:
    """
    Ищет контент по ID сначала в фильмах, потом в сериалах.
    Возвращает словарь с типом контента и данными, либо None.
    """
    movie_record = await pool.fetchrow("SELECT * FROM movies WHERE id = $1", content_id)
    if movie_record:
        return {'type': 'movie', 'data': movie_record}
    
    series_record = await pool.fetchrow("SELECT * FROM series WHERE id = $1", content_id)
    if series_record:
        return {'type': 'series', 'data': series_record}
        
    return None

async def get_all_series(pool: asyncpg.Pool) -> list:
    """
    Возвращает список всех сериалов из базы данных (только ID и название).
    """
    # Этот запрос выбирает только нужные поля для отображения в списке
    return await pool.fetch("SELECT id, title FROM series ORDER BY title")

async def get_season_by_id(pool: asyncpg.Pool, season_id: int) -> Optional[asyncpg.Record]:
    # Этот запрос получает данные о сезоне и о его родительском сериале
    query = """
    SELECT s.*, sr.title as series_title
    FROM seasons s
    JOIN series sr ON s.series_id = sr.id
    WHERE s.id = $1
    """
    return await pool.fetchrow(query, season_id)