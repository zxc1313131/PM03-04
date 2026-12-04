CREATE TABLE IF NOT EXISTS users (

    user_id INT AUTO_INCREMENT PRIMARY KEY,

    login VARCHAR(50) UNIQUE NOT NULL,

    password_hash VARCHAR(64) NOT NULL,      -- SHA-256 хеш (64 символа)

    role VARCHAR(50) NOT NULL DEFAULT 'Пользователь',

    is_blocked TINYINT(1) DEFAULT 0,

    failed_attempts INT DEFAULT 0

);





INSERT INTO users (login, password_hash, role) VALUES

('admin', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'Администратор'),

('user1', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'Пользователь');