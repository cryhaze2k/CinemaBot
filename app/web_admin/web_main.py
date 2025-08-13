# Файл: app/web_admin/web_main.py

from fastapi import FastAPI, Request, Form
from starlette.responses import RedirectResponse
from starlette.templating import Jinja2Templates
from starlette import status
from fastapi.staticfiles import StaticFiles
from app import database as db
from typing import Optional, List

# --- Инициализация приложения FastAPI ---
app = FastAPI(title="Админ-панель для бота")
templates = Jinja2Templates(directory="app/web_admin/templates")
app.mount("/static", StaticFiles(directory="app/web_admin/static"), name="static")
# --- Роуты ---

@app.get("/")
async def get_movies_list(request: Request):
    pool = request.app.state.pool
    movies = await db.get_movies_paginated(pool, page=1, limit=100)
    return templates.TemplateResponse("index.html", {"request": request, "movies_list": movies})

# --- ЛОГИКА ДЛЯ ФИЛЬМОВ ---
@app.get("/movies/add")
async def get_add_movie_form(request: Request):
    return templates.TemplateResponse("add_content.html", {"request": request})

@app.post("/movies/add")
async def process_add_movie_form(request: Request, id: str = Form(), title: str = Form(), description: str = Form(default=""), source_channel_id: int = Form(), source_message_id: int = Form()):
    pool = request.app.state.pool
    await db.add_movie(pool, id, title, description, source_channel_id, source_message_id)
    return RedirectResponse("/", status_code=status.HTTP_302_FOUND)

@app.get("/movies/edit/{movie_id}")
async def get_edit_movie_form(request: Request, movie_id: str):
    pool = request.app.state.pool
    movie = await db.get_movie_by_id(pool, movie_id)
    return templates.TemplateResponse("edit_movie.html", {"request": request, "movie": movie})

@app.post("/movies/edit/{movie_id}")
async def process_edit_movie_form(request: Request, movie_id: str, title: str = Form(), description: str = Form()):
    pool = request.app.state.pool
    await db.update_movie(pool, movie_id, title, description)
    return RedirectResponse("/", status_code=status.HTTP_302_FOUND)

@app.get("/movies/delete/{movie_id}")
async def delete_movie_by_id(request: Request, movie_id: str):
    pool = request.app.state.pool
    await db.delete_movie(pool, movie_id)
    return RedirectResponse("/", status_code=status.HTTP_302_FOUND)

# --- ЛОГИКА ДЛЯ ЖАНРОВ ---
@app.get("/genres")
async def get_genres_list(request: Request):
    pool = request.app.state.pool
    genres = await db.get_all_genres(pool)
    return templates.TemplateResponse("genres.html", {"request": request, "genres_list": genres})

@app.get("/genres/add")
async def get_add_genre_form(request: Request):
    return templates.TemplateResponse("add_genre.html", {"request": request})

@app.post("/genres/add")
async def process_add_genre_form(request: Request, name: str = Form()):
    pool = request.app.state.pool
    await db.add_genre(pool, name.strip())
    return RedirectResponse("/genres", status_code=status.HTTP_302_FOUND)

@app.get("/genres/delete/{genre_id}")
async def delete_genre(request: Request, genre_id: int):
    pool = request.app.state.pool
    await db.delete_genre(pool, genre_id)
    return RedirectResponse("/genres", status_code=status.HTTP_302_FOUND)

# --- ЛОГИКА ДЛЯ СЕРИАЛОВ ---
@app.get("/series")
async def get_series_list(request: Request):
    pool = request.app.state.pool
    series_list = await db.get_all_series(pool)
    return templates.TemplateResponse("series.html", {"request": request, "series_list": series_list})

@app.get("/series/add")
async def get_add_series_form(request: Request):
    return templates.TemplateResponse("add_series.html", {"request": request})

@app.post("/series/add")
async def process_add_series_form(request: Request, id: str = Form(), title: str = Form(), description: str = Form(default="")):
    pool = request.app.state.pool
    await db.add_series(pool, id.strip(), title, description)
    return RedirectResponse("/series", status_code=status.HTTP_302_FOUND)

# --- ЛОГИКА ДЛЯ УПРАВЛЕНИЯ СЕЗОНАМИ ---

@app.get("/series/{series_id}/seasons")
async def get_seasons_page(request: Request, series_id: str):
    """Отображает страницу с сезонами для конкретного сериала."""
    pool = request.app.state.pool
    
    # Получаем данные о самом сериале (для заголовка)
    series_data = await db.get_series_by_id(pool, series_id)
    if not series_data:
        return RedirectResponse("/series", status_code=status.HTTP_404_NOT_FOUND)
    
    # Получаем список сезонов этого сериала
    seasons_list = await db.get_seasons_by_series_id(pool, series_id)
    
    return templates.TemplateResponse(
        "seasons.html", 
        {
            "request": request, 
            "series": series_data, 
            "seasons_list": seasons_list
        }
    )

@app.post("/series/{series_id}/seasons/add")
async def process_add_season(request: Request, series_id: str, season_number: int = Form()):
    """Обрабатывает форму добавления нового сезона."""
    pool = request.app.state.pool
    await db.add_season(pool, series_id, season_number)
    
    # Перенаправляем пользователя обратно на страницу сезонов, чтобы он увидел изменения
    return RedirectResponse(f"/series/{series_id}/seasons", status_code=status.HTTP_302_FOUND)

# --- ЛОГИКА ДЛЯ УПРАВЛЕНИЯ СЕРИЯМИ ---

@app.get("/seasons/{season_id}/episodes")
async def get_episodes_page(request: Request, season_id: int):
    """Отображает страницу с сериями для конкретного сезона."""
    pool = request.app.state.pool
    
    # Получаем данные о сезоне (для заголовков и хлебных крошек)
    season_data = await db.get_season_by_id(pool, season_id)
    if not season_data:
        return RedirectResponse("/series", status_code=status.HTTP_404_NOT_FOUND)
        
    # Получаем список серий
    episodes_list = await db.get_episodes_by_season_id(pool, season_id)
    
    return templates.TemplateResponse(
        "episodes.html", 
        {
            "request": request, 
            "season": season_data, 
            "episodes_list": episodes_list
        }
    )

@app.post("/seasons/{season_id}/episodes/add")
async def process_add_episode(
    request: Request, 
    season_id: int, 
    episode_number: int = Form(),
    source_channel_id: int = Form(),
    source_message_id: int = Form()
):
    """Обрабатывает форму добавления новой серии."""
    pool = request.app.state.pool
    await db.add_episode(pool, season_id, episode_number, source_channel_id, source_message_id)
    
    # Перенаправляем обратно на страницу с сериями
    return RedirectResponse(f"/seasons/{season_id}/episodes", status_code=status.HTTP_302_FOUND)

# --- ЗАГЛУШКИ ДЛЯ НОВЫХ РАЗДЕЛОВ ---

# --- ЛОГИКА ДЛЯ УПРАВЛЕНИЯ ПОЛЬЗОВАТЕЛЯМИ ---

@app.get("/users")
async def get_users_page(request: Request, user_id: Optional[str] = None):
    """Отображает список пользователей или ищет по ID."""
    pool = request.app.state.pool
    users_list = []
    if user_id and user_id.isdigit():
        user = await db.get_user(pool, int(user_id))
        if user:
            users_list.append(user)
    else:
        users_list = await db.get_all_users(pool)
    
    return templates.TemplateResponse("users.html", {"request": request, "users_list": users_list})

@app.get("/users/toggle_block/{user_id}")
async def toggle_user_block(request: Request, user_id: int):
    """Блокирует или разблокирует пользователя."""
    pool = request.app.state.pool
    user = await db.get_user(pool, user_id)
    if user:
        await db.set_user_block_status(pool, user_id, not user['is_blocked'])
    return RedirectResponse("/users", status_code=status.HTTP_302_FOUND)

@app.get("/users/toggle_vip/{user_id}")
async def toggle_user_vip(request: Request, user_id: int):
    """Выдает или забирает VIP-статус."""
    pool = request.app.state.pool
    user = await db.get_user(pool, user_id)
    if user:
        await db.set_user_vip_status(pool, user_id, not user['is_vip'])
    return RedirectResponse("/users", status_code=status.HTTP_302_FOUND)

# --- ЛОГИКА ДЛЯ УПРАВЛЕНИЯ РЕКЛАМОЙ ---

@app.get("/ads")
async def get_ads_page(request: Request):
    """Отображает список рекламных постов."""
    pool = request.app.state.pool
    ads_list = await db.get_all_ads_paginated(pool, limit=100) # Получаем первые 100 постов
    return templates.TemplateResponse("ads.html", {"request": request, "ads_list": ads_list})

@app.get("/ads/add")
async def get_add_ad_form(request: Request):
    """Показывает форму для добавления рекламы."""
    return templates.TemplateResponse("add_ad.html", {"request": request})

@app.post("/ads/add")
async def process_add_ad_form(
    request: Request,
    ad_text: str = Form(),
    start_date: str = Form(),
    end_date: str = Form()
):
    """Обрабатывает форму и создает рекламный пост."""
    pool = request.app.state.pool
    # Преобразуем строки в даты (простая реализация)
    from datetime import datetime
    start_date_obj = datetime.strptime(start_date, '%Y-%m-%d')
    end_date_obj = datetime.strptime(end_date, '%Y-%m-%d')
    
    await db.add_new_ad(pool, ad_text, start_date_obj, end_date_obj)
    return RedirectResponse("/ads", status_code=status.HTTP_302_FOUND)

@app.get("/ads/delete/{ad_id}")
async def delete_ad_by_id(request: Request, ad_id: int):
    """Удаляет рекламный пост."""
    pool = request.app.state.pool
    await db.delete_ad(pool, ad_id)
    return RedirectResponse("/ads", status_code=status.HTTP_302_FOUND)