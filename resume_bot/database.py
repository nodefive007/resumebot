import aiosqlite
import datetime
from config import DB_PATH

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                analyses_today INTEGER DEFAULT 0,
                last_analysis_date DATE,
                is_premium INTEGER DEFAULT 0
            )
        """)
        # Миграция, если таблица уже существует без колонки is_premium или premium_until
        try:
            await db.execute("ALTER TABLE users ADD COLUMN is_premium INTEGER DEFAULT 0")
        except:
            pass
        try:
            await db.execute("ALTER TABLE users ADD COLUMN premium_until DATETIME")
        except:
            pass
        await db.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                resume_text TEXT,
                vacancy_text TEXT,
                result_text TEXT,
                tokens_used INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.commit()

async def get_or_create_user(user_id: int, username: str, first_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
            user = await cursor.fetchone()
            if not user:
                await db.execute(
                    "INSERT INTO users (user_id, username, first_name, last_analysis_date) VALUES (?, ?, ?, ?)",
                    (user_id, username, first_name, datetime.date.today().isoformat())
                )
                await db.commit()
                return await get_user(user_id)
            return user

async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchone()

async def check_limits(user_id: int) -> bool:
    user = await get_user(user_id)
    if not user:
        return False
    
    import datetime
    if user['premium_until']:
        try:
            premium_until = datetime.datetime.fromisoformat(user['premium_until'])
            if datetime.datetime.now() < premium_until:
                return True
        except:
            pass

    if user['is_premium']: # На случай если старый безлимит
        return True
    
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM analyses WHERE user_id = ?", (user_id,)) as cursor:
            count = await cursor.fetchone()
            return count[0] < 2  # Всего 2 бесплатных анализа на аккаунт

async def check_limits_and_increment(user_id: int) -> bool:
    # Инкремент теперь не нужен, так как мы считаем реальные строки в таблице analyses, 
    # которые добавятся после успешной генерации.
    return await check_limits(user_id)

async def save_analysis(user_id: int, resume_text: str, vacancy_text: str, result_text: str, tokens_used: int = 0):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO analyses (user_id, resume_text, vacancy_text, result_text, tokens_used) VALUES (?, ?, ?, ?, ?)",
            (user_id, resume_text, vacancy_text, result_text, tokens_used)
        )
        await db.commit()

async def set_premium(user_id: int, username: str = None, first_name: str = None):
    import datetime
    premium_until = (datetime.datetime.now() + datetime.timedelta(days=30)).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        # Пытаемся обновить. Если 0 строк изменилось, значит юзера нет - создаем.
        cursor = await db.execute(
            "UPDATE users SET is_premium = 1, premium_until = ? WHERE user_id = ?", 
            (premium_until, user_id)
        )
        if cursor.rowcount == 0:
            await db.execute(
                "INSERT INTO users (user_id, username, first_name, is_premium, premium_until) VALUES (?, ?, ?, 1, ?)",
                (user_id, username, first_name, premium_until)
            )
        await db.commit()
