-- Таблица пользователей (users)
-- Хранит информацию о пользователях бота.
CREATE TABLE IF NOT EXISTS users (
    id BIGINT PRIMARY KEY,
    username VARCHAR(255),
    name VARCHAR(255),
    registration_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    requests_count INTEGER DEFAULT 0,
    is_blocked BOOLEAN DEFAULT FALSE,
    is_vip BOOLEAN DEFAULT FALSE
);

-- Таблица фильмов (movies)
-- Хранит отдельные фильмы с указанием на их источник.
CREATE TABLE IF NOT EXISTS movies (
    id VARCHAR(255) PRIMARY KEY,
    title VARCHAR(255),
    description TEXT,
    source_channel_id BIGINT,
    source_message_id BIGINT
);

-- Таблица жанров (genres)
-- Справочник жанров для фильмов и сериалов.
CREATE TABLE IF NOT EXISTS genres (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL
);

-- Таблица-связка Фильм <-> Жанр (movie_genres)
-- Позволяет присваивать одному фильму несколько жанров.
CREATE TABLE IF NOT EXISTS movie_genres (
    movie_id VARCHAR(255) REFERENCES movies(id) ON DELETE CASCADE,
    genre_id INTEGER REFERENCES genres(id) ON DELETE CASCADE,
    PRIMARY KEY (movie_id, genre_id)
);

-- Таблица сериалов (series)
-- Основная информация о сериалах.
CREATE TABLE IF NOT EXISTS series (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Таблица-связка Сериал <-> Жанр (series_genres)
-- Позволяет присваивать одному сериалу несколько жанров.
CREATE TABLE IF NOT EXISTS series_genres (
    series_id INTEGER REFERENCES series(id) ON DELETE CASCADE,
    genre_id INTEGER REFERENCES genres(id) ON DELETE CASCADE,
    PRIMARY KEY (series_id, genre_id)
);

-- Таблица сезонов (seasons)
-- Хранит сезоны, привязанные к конкретному сериалу.
CREATE TABLE IF NOT EXISTS seasons (
    id SERIAL PRIMARY KEY,
    series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
    season_number INTEGER NOT NULL,
    UNIQUE(series_id, season_number) -- Один номер сезона на один сериал.
);

-- Таблица эпизодов (episodes)
-- Хранит отдельные эпизоды, привязанные к сезону.
CREATE TABLE IF NOT EXISTS episodes (
    id SERIAL PRIMARY KEY,
    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
    episode_number INTEGER NOT NULL,
    source_channel_id BIGINT NOT NULL,
    source_message_id BIGINT NOT NULL,
    UNIQUE(season_id, episode_number) -- Один номер эпизода на один сезон.
);

-- Таблица рекламных постов (ads)
-- Хранит рекламные сообщения для рассылки.
CREATE TABLE IF NOT EXISTS ads (
    id SERIAL PRIMARY KEY,
    ad_text TEXT NOT NULL,
    start_date TIMESTAMP WITH TIME ZONE NOT NULL,
    end_date TIMESTAMP WITH TIME ZONE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Таблица каналов-спонсоров (channels)
-- Каналы для проверки обязательной подписки.
CREATE TABLE IF NOT EXISTS channels (
    id BIGINT PRIMARY KEY,
    url VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
);

-- Таблица настроек бота (bot_settings)
-- Ключ-значение для хранения глобальных настроек.
CREATE TABLE IF NOT EXISTS bot_settings (
    setting_key VARCHAR(255) PRIMARY KEY,
    setting_value VARCHAR(255) NOT NULL
);

-- Базовые настройки по умолчанию.
-- ON CONFLICT DO NOTHING предотвращает ошибку, если настройки уже существуют.
INSERT INTO bot_settings (setting_key, setting_value) VALUES
('subscription_check_enabled', 'true'),
('maintenance_mode_enabled', 'false'),
('ad_frequency', '5')
ON CONFLICT (setting_key) DO NOTHING;