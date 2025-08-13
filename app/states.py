from aiogram.fsm.state import State, StatesGroup

class UserStates(StatesGroup):
    waiting_for_movie_code = State()

class MovieManagement(StatesGroup):
    add_waiting_for_id = State()
    add_waiting_for_title = State()
    add_waiting_for_description = State()
    add_waiting_for_video = State()
    find_waiting_for_id = State()
    edit_waiting_for_id = State()
    choosing_genres = State()
    edit_chosen_movie = State()
    edit_waiting_for_new_title = State()
    edit_waiting_for_new_description = State()
    delete_waiting_for_id = State()
    viewing_list = State()

class AdManagement(StatesGroup):
    # Добавление
    waiting_for_ad_text = State()
    choosing_start_date = State()
    choosing_end_date = State()
    # Редактирование и управление
    list_view = State()
    chosen_ad = State()
    editing_ad_text = State()
    editing_start_date = State()
    editing_end_date = State()

class Mailing(StatesGroup):
    waiting_for_message = State()
    waiting_for_confirmation = State()

class UserManagement(StatesGroup):
    waiting_for_user_id = State()

class SettingsManagement(StatesGroup):
    waiting_for_new_ad_frequency = State()

class ChannelManagement(StatesGroup):
    add_waiting_for_id = State()
    add_waiting_for_url = State()
    delete_waiting_for_id = State()

class SeriesManagement(StatesGroup):
    add_waiting_for_id = State()          # Новое состояние для ввода ID
    add_waiting_for_title = State()
    add_waiting_for_description = State()
    choosing_genres = State()             # Новое состояние для выбора жанров
    add_waiting_for_season_number = State()
    add_waiting_for_episode = State()

class GenreManagement(StatesGroup):
    add_waiting_for_name = State()
    delete_waiting_for_id = State()