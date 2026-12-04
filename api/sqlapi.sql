
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    login VARCHAR(50) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content TEXT,
    id_user INT,
    created_at DATE,
    FOREIGN KEY (id_user) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO users (login) VALUES 
('user25'), ('admin_it'), ('manager01');

INSERT INTO notes (title, content, id_user, created_at) VALUES
('Конференция ИТ', 'Обсуждение новых технологий', 1, '2026-03-15'),
('Релиз проекта', 'Выкатка версии 1.0', 2, '2026-10-28'),
('Планёрка отдела', 'Распределение задач', 1, '2026-10-25'),
('Обновление сервера', 'Миграция на новую версию', 3, '2026-09-10'),
('Тестирование API', 'Проверка эндпоинтов', 2, '2026-10-20');