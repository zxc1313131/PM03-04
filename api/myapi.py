from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pymysql
from datetime import datetime

app = FastAPI(title="Notes API", version="1.0")

# Разрешаем CORS для GUI-клиента
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",   
    "database": "enterprise_db",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

def get_db_connection():
    """Создание подключения к БД"""
    try:
        return pymysql.connect(**DB_CONFIG)
    except pymysql.Error as e:
        raise RuntimeError(f"Ошибка подключения к БД: {e}")


@app.get("/notes")
def get_notes():
    """
    Возвращает список заметок с обработкой данных:
    - title_user = "{title} - {login}"
    - formatted_date = "ДД.ММ.ГГГГ"
    """
    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT n.id, n.title, u.login, n.content, n.created_at
                FROM notes n
                LEFT JOIN users u ON n.id_user = u.id
                ORDER BY n.id
            """)
            rows = cursor.fetchall()

        result = []
        for row in rows:
            login = row["login"] if row["login"] else "unknown"
            title_user = f"{row['title']} - {login}"

            created_at = row["created_at"]
            if isinstance(created_at, datetime):
                formatted_date = created_at.strftime("%d.%m.%Y")
            elif created_at:
                try:
                    date_obj = datetime.strptime(str(created_at), "%Y-%m-%d")
                    formatted_date = date_obj.strftime("%d.%m.%Y")
                except ValueError:
                    formatted_date = str(created_at)
            else:
                formatted_date = ""

            result.append({
                "id": row["id"],
                "title_user": title_user,
                "content": row["content"],
                "formatted_date": formatted_date
            })

        return result

    except RuntimeError as e:
        raise HTTPException(status_code=500, detail={"error": str(e)})
    except pymysql.Error as e:
        raise HTTPException(
            status_code=500, 
            detail={"error": f"Ошибка базы данных: {str(e)}"}
        )
    except Exception as e:
        raise HTTPException(
            status_code=400, 
            detail={"error": f"Некорректный запрос: {str(e)}"}
        )
    finally:
        if conn:
            conn.close()


@app.get("/notes_error")
def get_notes_error():
    """Намеренно вызываем ошибку подключения к несуществующей БД"""
    bad_config = DB_CONFIG.copy()
    bad_config["database"] = "non_existent_db"
    try:
        conn = pymysql.connect(**bad_config)
        conn.close()
    except pymysql.Error as e:
        raise HTTPException(
            status_code=500,
            detail={"error": f"Ошибка подключения к базе данных: {str(e)}"}
        )