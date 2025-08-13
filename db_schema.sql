-- Таблица пользователей (users)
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
CREATE TABLE IF NOT EXISTS movies (
    id VARCHAR(255) PRIMARY KEY,
    title VARCHAR(255),
    description TEXT,
    source_channel_id BIGINT,
    source_message_id BIGINT
);

-- Таблица рекламных постов (ads)
CREATE TABLE IF NOT EXISTS ads (
    id SERIAL PRIMARY KEY,
    ad_text TEXT NOT NULL,
    start_date TIMESTAMP WITH TIME ZONE NOT NULL,
    end_date TIMESTAMP WITH TIME ZONE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Таблица каналов-спонсоров (channels)
CREATE TABLE IF NOT EXISTS channels (
    id BIGINT PRIMARY KEY,
    url VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
);

-- Таблица настроек бота (bot_settings)
CREATE TABLE IF NOT EXISTS bot_settings (
    setting_key VARCHAR(255) PRIMARY KEY,
    setting_value VARCHAR(255) NOT NULL
);

-- Базовые настройки (не будут перезаписаны, если уже существуют)
INSERT INTO bot_settings (setting_key, setting_value) VALUES
('subscription_check_enabled', 'true'),
('maintenance_mode_enabled', 'false'),
('ad_frequency', '5')
ON CONFLICT (setting_key) DO NOTHING;