# main.py — учебное приложение: авторизация с капчей-пазлом и панель администратора
# Запуск: python main.py (рядом должны лежать 1.jpg, 2.jpg, 3.jpg, 4.jpg для капчи)
# Если картинок нет, капча показывается номерованными плитками 1-4 — логика та же.
# Тестовые пользователи (создаются при первом запуске): admin / admin123 (Администратор), user / user123 (Пользователь)
import hashlib
import os
import random
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# --- ВИЗУАЛ: минимальный дизайн. Меняйте только эти константы, чтобы изменить вид ---
WINDOW_BG = 'white'  # ВИЗУАЛ: фон всех окон ('white' — белый, можно 'lightgray')
WINDOW_FG = 'black'  # ВИЗУАЛ: цвет текста
BUTTON_OK_BG = 'green'  # ВИЗУАЛ: зелёная кнопка — Войти / Сохранить
BUTTON_CANCEL_BG = 'red'  # ВИЗУАЛ: красная кнопка — Отмена / Выход
LOGIN_WINDOW_SIZE = '520x720'  # ВИЗУАЛ: размер окна авторизации
ADMIN_WINDOW_SIZE = '800x600'  # ВИЗУАЛ: размер окна администратора
USER_WINDOW_SIZE = '500x350'  # ВИЗУАЛ: размер окна пользователя
EDITOR_WINDOW_SIZE = '400x400'  # ВИЗУАЛ: размер окна добавления/редактирования
MAX_FAILED_ATTEMPTS = 3  # Число неверных попыток подряд, после которого аккаунт блокируется
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'users.db')
CAPTCHA_IMAGE_NAMES = ['1.png', '2.png', '3.png', '4.png']  # КАПЧА: файлы рядом с main.py


def get_password_hash(password):
    # Храним не сам пароль, а его SHA-256 хэш.
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def get_db_connection():
    return sqlite3.connect(DB_PATH)


def init_database():
    # Создаёт таблицу Пользователи и тестовых пользователей, если их ещё нет.
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, login TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL, is_blocked INTEGER NOT NULL DEFAULT 0, failed_attempts INTEGER NOT NULL DEFAULT 0)')
        for login, password, role in [('admin', 'admin123', 'Администратор'), ('user', 'user123', 'Пользователь')]:
            cursor.execute('INSERT OR IGNORE INTO users (login, password_hash, role) VALUES (?, ?, ?)', (login, get_password_hash(password), role))
        connection.commit()
        connection.close()
    except sqlite3.Error as error:
        messagebox.showerror('Ошибка базы данных', 'Не удалось подготовить базу данных.\n' + str(error))


def get_user_by_login(login):
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute('SELECT id, login, password_hash, role, is_blocked, failed_attempts FROM users WHERE login = ?', (login,))
        user_row = cursor.fetchone()
        connection.close()
        return user_row
    except sqlite3.Error as error:
        messagebox.showerror('Ошибка базы данных', 'Не удалось прочитать пользователя.\n' + str(error))
        return None


def increment_failed_attempts(login):
    # Возвращает (число попыток, заблокирован ли теперь). Блокирует при достижении лимита.
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute('UPDATE users SET failed_attempts = failed_attempts + 1 WHERE login = ?', (login,))
        connection.commit()
        cursor.execute('SELECT failed_attempts FROM users WHERE login = ?', (login,))
        attempts = cursor.fetchone()[0]
        is_blocked = attempts >= MAX_FAILED_ATTEMPTS
        if is_blocked:
            cursor.execute('UPDATE users SET is_blocked = 1 WHERE login = ?', (login,))
            connection.commit()
        connection.close()
        return attempts, is_blocked
    except sqlite3.Error as error:
        messagebox.showerror('Ошибка базы данных', 'Не удалось обновить счётчик попыток.\n' + str(error))
        return 0, False


def reset_failed_attempts(login):
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute('UPDATE users SET failed_attempts = 0 WHERE login = ?', (login,))
        connection.commit()
        connection.close()
    except sqlite3.Error:
        pass


class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Авторизация')
        self.geometry(LOGIN_WINDOW_SIZE)
        self.configure(bg=WINDOW_BG)
        self.resizable(False, False)
        self.captcha_order = [1, 2, 3, 4]
        self.captcha_passed = False
        self.selected_captcha_index = None
        self.captcha_photos = {}
        self.load_captcha_images()
        self.build_widgets()
        self.shuffle_captcha()

    def load_captcha_images(self):
        # КАПЧА: грузим 1.jpg-4.jpg. Если файла или Pillow нет — плитки останутся номерованными.
        if not PIL_AVAILABLE:
            return
        for number, image_name in enumerate(CAPTCHA_IMAGE_NAMES, start=1):
            image_path = os.path.join(BASE_DIR, image_name)
            if not os.path.exists(image_path):
                continue
            try:
                image = Image.open(image_path).resize((140, 140))
                self.captcha_photos[number] = ImageTk.PhotoImage(image)
            except Exception:
                continue

    def build_widgets(self):
        tk.Label(self, text='Авторизация', bg=WINDOW_BG, fg=WINDOW_FG, font=('Arial', 18, 'bold')).pack(pady=15)
        tk.Label(self, text='Логин', bg=WINDOW_BG, fg=WINDOW_FG).pack(anchor='w', padx=40)
        self.login_entry = tk.Entry(self, width=40)
        self.login_entry.pack(pady=5)
        tk.Label(self, text='Пароль', bg=WINDOW_BG, fg=WINDOW_FG).pack(anchor='w', padx=40)
        self.password_entry = tk.Entry(self, width=40, show='*')
        self.password_entry.pack(pady=5)
        tk.Label(self, text='Капча: соберите картинку. Нажмите на две плитки, чтобы поменять их местами, затем нажмите «Проверить пазл».', bg=WINDOW_BG, fg=WINDOW_FG, wraplength=440, justify='left').pack(pady=10)
        self.captcha_frame = tk.Frame(self, bg=WINDOW_BG)
        self.captcha_frame.pack(pady=10)
        self.captcha_buttons = []
        for index in range(4):
            captcha_button = tk.Button(self.captcha_frame, command=lambda idx=index: self.on_captcha_click(idx))
            captcha_button.grid(row=index // 2, column=index % 2, padx=5, pady=5)
            self.captcha_buttons.append(captcha_button)
        self.captcha_status_label = tk.Label(self, text='Пазл не собран', bg=WINDOW_BG, fg=WINDOW_FG)
        self.captcha_status_label.pack(pady=5)
        self.check_puzzle_button = tk.Button(self, text='Проверить пазл', bg=WINDOW_BG, fg=WINDOW_FG, command=self.check_captcha)
        self.check_puzzle_button.pack(pady=5)
        self.login_button = tk.Button(self, text='Войти', bg=BUTTON_OK_BG, fg='white', width=20, command=self.on_login_click)
        self.login_button.pack(pady=15)

    def shuffle_captcha(self):
        random.shuffle(self.captcha_order)
        if self.captcha_order == [1, 2, 3, 4]:
            random.shuffle(self.captcha_order)
        self.captcha_passed = False
        self.selected_captcha_index = None
        self.refresh_captcha_buttons()
        self.captcha_status_label.config(text='Пазл не собран', fg=WINDOW_FG)

    def refresh_captcha_buttons(self):
        for index, number in enumerate(self.captcha_order):
            button = self.captcha_buttons[index]
            if number in self.captcha_photos:
                button.config(image=self.captcha_photos[number], text='', width=140, height=140)
            else:
                button.config(image='', text=str(number), width=12, height=6)
            # ВИЗУАЛ: выбранная плитка — чёрная. Поменяйте 'black'/'white' ниже, чтобы изменить подсветку.
            if index == self.selected_captcha_index:
                button.config(bg='black', fg='white')
            else:
                button.config(bg=WINDOW_BG, fg=WINDOW_FG)

    def on_captcha_click(self, index):
        if self.selected_captcha_index is None:
            self.selected_captcha_index = index
        elif self.selected_captcha_index == index:
            self.selected_captcha_index = None
        else:
            first = self.selected_captcha_index
            self.captcha_order[first], self.captcha_order[index] = self.captcha_order[index], self.captcha_order[first]
            self.selected_captcha_index = None
            self.captcha_passed = False
            self.captcha_status_label.config(text='Пазл не собран', fg=WINDOW_FG)
        self.refresh_captcha_buttons()

    def check_captcha(self):
        if self.captcha_order == [1, 2, 3, 4]:
            self.captcha_passed = True
            self.captcha_status_label.config(text='Пазл собран верно. Можно авторизоваться.', fg='green')
            messagebox.showinfo('Капча', 'Пазл собран верно. Теперь можно авторизоваться.')
        else:
            self.captcha_passed = False
            self.captcha_status_label.config(text='Пазл собран неверно. Попробуйте ещё раз.', fg='red')
            login = self.login_entry.get().strip()
            if login:
                user_row = get_user_by_login(login)
                if user_row is not None:
                    attempts, is_blocked = increment_failed_attempts(login)
                    if is_blocked:
                        messagebox.showerror('Учётная запись заблокирована', 'Вы заблокированы. Обратитесь к администратору')
                        return
                    messagebox.showerror('Ошибка капчи', 'Пазл собран неверно. Попробуйте ещё раз. Осталось попыток до блокировки: ' + str(MAX_FAILED_ATTEMPTS - attempts))
                    return
            messagebox.showerror('Ошибка капчи', 'Пазл собран неверно. Попробуйте ещё раз.')

    def on_login_click(self):
        login = self.login_entry.get().strip()
        password = self.password_entry.get()
        if not login or not password:
            messagebox.showwarning('Заполните поля', 'Поля «Логин» и «Пароль» обязательны для заполнения. Введите логин и пароль.')
            return
        if not self.captcha_passed:
            messagebox.showwarning('Капча не пройдена', 'Сначала соберите пазл и нажмите «Проверить пазл». Без верно собранного пазла вход невозможен.')
            return
        user_row = get_user_by_login(login)
        if user_row is None:
            messagebox.showerror('Ошибка входа', 'Вы ввели неверный логин или пароль. Пожалуйста проверьте ещё раз введенные данные')
            return
        user_id, user_login, password_hash, role, is_blocked, failed_attempts = user_row
        if is_blocked:
            messagebox.showerror('Учётная запись заблокирована', 'Вы заблокированы. Обратитесь к администратору')
            return
        if get_password_hash(password) != password_hash:
            attempts, now_blocked = increment_failed_attempts(login)
            if now_blocked:
                messagebox.showerror('Учётная запись заблокирована', 'Вы заблокированы. Обратитесь к администратору')
            else:
                messagebox.showerror('Ошибка входа', 'Вы ввели неверный логин или пароль. Пожалуйста проверьте ещё раз введенные данные')
            return
        reset_failed_attempts(login)
        messagebox.showinfo('Успешная авторизация', 'Вы успешно авторизовались')
        self.withdraw()
        if role == 'Администратор':
            AdminWindow(self, login)
        else:
            UserWindow(self, login, role)


class UserWindow(tk.Toplevel):
    def __init__(self, parent, login, role):
        super().__init__(parent)
        self.parent = parent
        self.title('Рабочий стол пользователя')
        self.geometry(USER_WINDOW_SIZE)
        self.configure(bg=WINDOW_BG)
        tk.Label(self, text='Добро пожаловать, ' + login, bg=WINDOW_BG, fg=WINDOW_FG, font=('Arial', 14, 'bold')).pack(pady=30)
        tk.Label(self, text='Ваша роль: ' + role, bg=WINDOW_BG, fg=WINDOW_FG).pack(pady=10)
        tk.Label(self, text='Вы успешно авторизовались.', bg=WINDOW_BG, fg=WINDOW_FG).pack(pady=10)
        tk.Button(self, text='Выйти', bg=BUTTON_CANCEL_BG, fg='white', width=20, command=self.on_exit_click).pack(pady=30)
        self.protocol('WM_DELETE_WINDOW', self.on_exit_click)

    def on_exit_click(self):
        self.destroy()
        self.parent.deiconify()
        self.parent.shuffle_captcha()
        self.parent.password_entry.delete(0, tk.END)


class AdminWindow(tk.Toplevel):
    def __init__(self, parent, login):
        super().__init__(parent)
        self.parent = parent
        self.title('Рабочий стол администратора')
        self.geometry(ADMIN_WINDOW_SIZE)
        self.configure(bg=WINDOW_BG)
        tk.Label(self, text='Администратор: ' + login, bg=WINDOW_BG, fg=WINDOW_FG, font=('Arial', 14, 'bold')).pack(pady=10)
        columns = ('login', 'role', 'blocked', 'failed')
        self.users_tree = ttk.Treeview(self, columns=columns, show='headings', height=15)
        self.users_tree.heading('login', text='Логин')
        self.users_tree.heading('role', text='Роль')
        self.users_tree.heading('blocked', text='Заблокирован')
        self.users_tree.heading('failed', text='Неверных попыток')
        self.users_tree.pack(padx=20, pady=10, fill='both', expand=True)
        buttons_frame = tk.Frame(self, bg=WINDOW_BG)
        buttons_frame.pack(pady=10)
        tk.Button(buttons_frame, text='Добавить', bg=BUTTON_OK_BG, fg='white', width=15, command=self.on_add_click).grid(row=0, column=0, padx=5)
        tk.Button(buttons_frame, text='Изменить', bg=WINDOW_BG, fg=WINDOW_FG, width=15, command=self.on_edit_click).grid(row=0, column=1, padx=5)
        tk.Button(buttons_frame, text='Снять блокировку', bg=WINDOW_BG, fg=WINDOW_FG, width=18, command=self.on_unblock_click).grid(row=0, column=2, padx=5)
        tk.Button(buttons_frame, text='Обновить', bg=WINDOW_BG, fg=WINDOW_FG, width=15, command=self.refresh_users).grid(row=0, column=3, padx=5)
        tk.Button(buttons_frame, text='Выйти', bg=BUTTON_CANCEL_BG, fg='white', width=15, command=self.on_exit_click).grid(row=0, column=4, padx=5)
        self.refresh_users()
        self.protocol('WM_DELETE_WINDOW', self.on_exit_click)

    def refresh_users(self):
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute('SELECT login, role, is_blocked, failed_attempts FROM users ORDER BY login')
            for login, role, is_blocked, failed_attempts in cursor.fetchall():
                self.users_tree.insert('', tk.END, values=(login, role, 'Да' if is_blocked else 'Нет', failed_attempts))
            connection.close()
        except sqlite3.Error as error:
            messagebox.showerror('Ошибка базы данных', 'Не удалось загрузить список пользователей.\n' + str(error))

    def get_selected_login(self):
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning('Не выбран пользователь', 'Сначала выберите пользователя в списке.')
            return None
        return self.users_tree.item(selected[0])['values'][0]

    def on_add_click(self):
        UserEditorWindow(self, None, self.refresh_users)

    def on_edit_click(self):
        login = self.get_selected_login()
        if login:
            UserEditorWindow(self, get_user_by_login(login), self.refresh_users)

    def on_unblock_click(self):
        login = self.get_selected_login()
        if not login:
            return
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute('UPDATE users SET is_blocked = 0, failed_attempts = 0 WHERE login = ?', (login,))
            connection.commit()
            connection.close()
            messagebox.showinfo('Блокировка снята', 'Блокировка пользователя «' + login + '» снята. Теперь он снова может авторизоваться.')
            self.refresh_users()
        except sqlite3.Error as error:
            messagebox.showerror('Ошибка базы данных', 'Не удалось снять блокировку.\n' + str(error))

    def on_exit_click(self):
        self.destroy()
        self.parent.deiconify()
        self.parent.shuffle_captcha()
        self.parent.password_entry.delete(0, tk.END)


class UserEditorWindow(tk.Toplevel):
    def __init__(self, parent, user_row, on_saved):
        super().__init__(parent)
        self.user_row = user_row
        self.on_saved = on_saved
        self.title('Редактирование пользователя' if user_row else 'Добавление пользователя')
        self.geometry(EDITOR_WINDOW_SIZE)
        self.configure(bg=WINDOW_BG)
        self.resizable(False, False)
        tk.Label(self, text='Логин', bg=WINDOW_BG, fg=WINDOW_FG).pack(anchor='w', padx=40, pady=(15, 0))
        self.login_entry = tk.Entry(self, width=35)
        self.login_entry.pack(pady=5)
        tk.Label(self, text='Пароль', bg=WINDOW_BG, fg=WINDOW_FG).pack(anchor='w', padx=40)
        self.password_entry = tk.Entry(self, width=35, show='*')
        self.password_entry.pack(pady=5)
        if user_row:
            tk.Label(self, text='Оставьте пароль пустым, чтобы не менять его.', bg=WINDOW_BG, fg=WINDOW_FG).pack()
        tk.Label(self, text='Роль', bg=WINDOW_BG, fg=WINDOW_FG).pack(anchor='w', padx=40, pady=(10, 0))
        self.role_combobox = ttk.Combobox(self, values=['Пользователь', 'Администратор'], state='readonly', width=33)
        self.role_combobox.pack(pady=5)
        self.role_combobox.set('Пользователь')
        self.is_blocked_var = tk.BooleanVar(value=False)
        self.blocked_check = tk.Checkbutton(self, text='Заблокирован', variable=self.is_blocked_var, bg=WINDOW_BG, fg=WINDOW_FG)
        self.blocked_check.pack(pady=10)
        if user_row:
            self.login_entry.insert(0, user_row[1])
            self.role_combobox.set(user_row[3])
            self.is_blocked_var.set(bool(user_row[4]))
        buttons_frame = tk.Frame(self, bg=WINDOW_BG)
        buttons_frame.pack(pady=15)
        tk.Button(buttons_frame, text='Сохранить', bg=BUTTON_OK_BG, fg='white', width=15, command=self.on_save_click).grid(row=0, column=0, padx=5)
        tk.Button(buttons_frame, text='Отмена', bg=BUTTON_CANCEL_BG, fg='white', width=15, command=self.destroy).grid(row=0, column=1, padx=5)

    def on_save_click(self):
        login = self.login_entry.get().strip()
        password = self.password_entry.get()
        role = self.role_combobox.get()
        is_blocked = 1 if self.is_blocked_var.get() else 0
        if not login:
            messagebox.showwarning('Заполните поля', 'Поле «Логин» обязательно для заполнения. Введите логин.')
            return
        if self.user_row is None and not password:
            messagebox.showwarning('Заполните поля', 'Поле «Пароль» обязательно для заполнения при добавлении пользователя. Введите пароль.')
            return
        if role not in ('Пользователь', 'Администратор'):
            messagebox.showwarning('Выберите роль', 'Выберите роль: «Пользователь» или «Администратор».')
            return
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            existing = get_user_by_login(login)
            if self.user_row is None:
                if existing is not None:
                    connection.close()
                    messagebox.showwarning('Пользователь уже существует', 'Пользователь с логином «' + login + '» уже существует в базе данных. Укажите другой логин.')
                    return
                cursor.execute('INSERT INTO users (login, password_hash, role, is_blocked) VALUES (?, ?, ?, ?)', (login, get_password_hash(password), role, is_blocked))
            else:
                if existing is not None and existing[0] != self.user_row[0]:
                    connection.close()
                    messagebox.showwarning('Пользователь уже существует', 'Пользователь с логином «' + login + '» уже существует в базе данных. Укажите другой логин.')
                    return
                if password:
                    cursor.execute('UPDATE users SET login = ?, password_hash = ?, role = ?, is_blocked = ?, failed_attempts = 0 WHERE id = ?', (login, get_password_hash(password), role, is_blocked, self.user_row[0]))
                else:
                    cursor.execute('UPDATE users SET login = ?, role = ?, is_blocked = ?, failed_attempts = 0 WHERE id = ?', (login, role, is_blocked, self.user_row[0]))
            connection.commit()
            connection.close()
        except sqlite3.Error as error:
            messagebox.showerror('Ошибка базы данных', 'Не удалось сохранить пользователя.\n' + str(error))
            return
        messagebox.showinfo('Сохранено', 'Данные пользователя «' + login + '» сохранены.')
        self.on_saved()
        self.destroy()


def main():
    try:
        init_database()
        app = LoginWindow()
        app.mainloop()
    except Exception as error:
        # Приложение не должно завершаться аварийно без объяснения причины.
        try:
            messagebox.showerror('Ошибка приложения', 'Произошла ошибка.\n' + str(error))
        except Exception:
            print('Ошибка приложения:', error)


if __name__ == '__main__':
    main()
