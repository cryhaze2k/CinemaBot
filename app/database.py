import asyncpg
from typing import Optional, List
from datetime import datetime

# --- Пользователи ---
async def add_user(pool: asyncpg.Pool, user_id: int, username: str, name: str):
    await pool.execute("INSERT INTO users (id, username, name) VALUES ($1, $2, $3) ON CONFLICT (id) DO NOTHING", user_id, username, name)

async def get_user(pool: asyncpg.Pool, user_id: int) -> Optional[asyncpg.Record]:
    return await pool.fetchrow("SELECT * FROM users WHERE id = $1", user_id)

async def get_all_users(pool: asyncpg.Pool) -> List[asyncpg.Record]:
    return await pool.fetch("SELECT id FROM users")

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