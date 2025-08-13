import calendar
from datetime import datetime, timedelta
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

def get_main_menu_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="🚀 Главное меню")
    builder.button(text="🎲 Случайный фильм")
    builder.button(text="💬 Связаться с нами")
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True)

def get_admin_dashboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🎬 Управление контентом", callback_data="admin_content")
    builder.button(text="📢 Управление рекламой", callback_data="admin_ads")
    builder.button(text="📢 Управление каналами", callback_data="admin_channels")
    builder.button(text="👥 Управление пользователями", callback_data="admin_users")
    builder.button(text="⚙️ Настройки бота", callback_data="admin_settings")
    builder.button(text="📊 Статистика", callback_data="admin_stats")
    builder.button(text="📨 Рассылка", callback_data="admin_mailing")
    builder.adjust(2)
    return builder.as_markup()

def back_to_main_admin_kb(menu: str = "admin_dashboard") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Назад", callback_data=menu)
    return builder.as_markup()

def content_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить фильм", callback_data="add_movie")
    builder.button(text="🔍 Найти по ID", callback_data="find_movie")
    builder.button(text="📋 Показать списком", callback_data="list_movies_0")
    builder.button(text="✏️ Редактировать фильм", callback_data="edit_movie")
    builder.button(text="🗑️ Удалить фильм", callback_data="delete_movie")
    builder.button(text="⬅️ Назад", callback_data="admin_dashboard")
    builder.adjust(2, 1, 2, 1)
    return builder.as_markup()

def movie_list_navigation_kb(current_page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    row = []
    if current_page > 0: row.append(InlineKeyboardButton(text="⬅️", callback_data=f"list_movies_{current_page - 1}"))
    else: row.append(InlineKeyboardButton(text=" ", callback_data="dummy"))
    row.append(InlineKeyboardButton(text=f"{current_page + 1}/{total_pages}", callback_data="dummy"))
    if current_page + 1 < total_pages: row.append(InlineKeyboardButton(text="➡️", callback_data=f"list_movies_{current_page + 1}"))
    else: row.append(InlineKeyboardButton(text=" ", callback_data="dummy"))
    builder.row(*row)
    builder.row(InlineKeyboardButton(text="↩️ В меню контента", callback_data="admin_content"))
    return builder.as_markup()

def edit_movie_options_kb(movie_id: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Изменить название", callback_data=f"edit_title_{movie_id}")
    builder.button(text="Изменить описание", callback_data=f"edit_desc_{movie_id}")
    builder.button(text="⬅️ Назад к выбору фильма", callback_data="edit_movie")
    builder.adjust(1)
    return builder.as_markup()

def confirm_delete_kb(movie_id: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, удалить", callback_data=f"confirm_delete_{movie_id}")
    builder.button(text="❌ Отмена", callback_data="admin_content")
    return builder.as_markup()

def ad_management_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить рекламный пост", callback_data="add_ad")
    builder.button(text="📋 Список постов", callback_data="list_ads_0")
    builder.button(text="⬅️ Назад", callback_data="admin_dashboard")
    builder.adjust(1)
    return builder.as_markup()

def ad_list_navigation_kb(current_page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    row = []
    if current_page > 0: row.append(InlineKeyboardButton(text="⬅️", callback_data=f"list_ads_{current_page - 1}"))
    else: row.append(InlineKeyboardButton(text=" ", callback_data="dummy"))
    row.append(InlineKeyboardButton(text=f"{current_page + 1}/{total_pages}", callback_data="dummy"))
    if current_page + 1 < total_pages: row.append(InlineKeyboardButton(text="➡️", callback_data=f"list_ads_{current_page + 1}"))
    else: row.append(InlineKeyboardButton(text=" ", callback_data="dummy"))
    builder.row(*row)
    builder.row(InlineKeyboardButton(text="↩️ В меню рекламы", callback_data="admin_ads"))
    return builder.as_markup()

def ad_manage_options_kb(ad_id: int, is_active: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    activity_text = "🟢 Сделать активным" if not is_active else "🔴 Сделать неактивным"
    builder.button(text=activity_text, callback_data=f"toggle_ad_{ad_id}")
    builder.button(text="✏️ Изменить текст", callback_data=f"edit_ad_text_{ad_id}")
    builder.button(text="🗓 Изменить дату начала", callback_data=f"edit_ad_start_{ad_id}")
    builder.button(text="🗓 Изменить дату окончания", callback_data=f"edit_ad_end_{ad_id}")
    builder.button(text="🗑️ Удалить пост", callback_data=f"delete_ad_confirm_{ad_id}")
    builder.button(text="⬅️ К списку постов", callback_data="list_ads_0")
    builder.adjust(1)
    return builder.as_markup()

def confirm_ad_delete_kb(ad_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, удалить", callback_data=f"confirm_delete_ad_{ad_id}")
    builder.button(text="❌ Отмена", callback_data=f"manage_ad_{ad_id}")
    return builder.as_markup()

def create_calendar(year: int, month: int, prefix: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    month_name = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"][month - 1]
    builder.row(InlineKeyboardButton(text=f"{month_name} {year}", callback_data="dummy"))
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    builder.row(*[InlineKeyboardButton(text=day, callback_data="dummy") for day in days])
    for week in calendar.monthcalendar(year, month):
        row_buttons = [InlineKeyboardButton(text=str(day) if day != 0 else " ", callback_data=f"{prefix}_day_{year}-{month:02d}-{day:02d}") if day != 0 else InlineKeyboardButton(text=" ", callback_data="dummy") for day in week]
        builder.row(*row_buttons)
    prev_m, next_m = (datetime(year, month, 1) - timedelta(days=1)), (datetime(year, month, 1) + timedelta(days=32))
    builder.row(
        InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}_nav_{prev_m.year}-{prev_m.month}"),
        InlineKeyboardButton(text="Сегодня", callback_data=f"{prefix}_day_{datetime.now().strftime('%Y-%m-%d')}"),
        InlineKeyboardButton(text="➡️", callback_data=f"{prefix}_nav_{next_m.year}-{next_m.month}")
    )
    return builder.as_markup()

def mailing_confirmation_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить всем", callback_data="confirm_mailing")
    builder.button(text="❌ Отмена", callback_data="cancel_mailing")
    return builder.as_markup()

def user_manage_kb(user_id: int, is_blocked: bool, is_vip: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    block_text = "✅ Разблокировать" if is_blocked else "🚫 Заблокировать"
    vip_text = "⭐ Забрать VIP" if is_vip else "⭐ Выдать VIP"
    builder.button(text=block_text, callback_data=f"toggle_block_{user_id}")
    builder.button(text=vip_text, callback_data=f"toggle_vip_{user_id}")
    builder.button(text="⬅️ Назад", callback_data="admin_users")
    builder.adjust(2, 1)
    return builder.as_markup()

def channels_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить канал", callback_data="add_channel")
    builder.button(text="➖ Удалить канал", callback_data="delete_channel")
    builder.button(text="⬅️ Назад", callback_data="admin_dashboard")
    builder.adjust(2, 1)
    return builder.as_markup()

def settings_menu_kb(sub_check: bool, maint_mode: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    sub_text = "Выключить проверку подписки" if sub_check else "Включить проверку подписки"
    maint_text = "Выключить тех. режим" if maint_mode else "Включить тех. режим"
    builder.button(text=sub_text, callback_data="toggle_sub_check")
    builder.button(text=maint_text, callback_data="toggle_maint_mode")
    builder.button(text="📈 Изменить частоту рекламы", callback_data="change_ad_freq")
    builder.button(text="⬅️ Назад", callback_data="admin_dashboard")
    builder.adjust(1)
    return builder.as_markup()