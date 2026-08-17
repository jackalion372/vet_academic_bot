import time
from datetime import datetime
import aiosqlite
import logging
from config import DB_PATH

logger = logging.getLogger(__name__)

async def get_db():
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    return db

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        # Table: bot_sessions
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bot_sessions (
                chat_id TEXT PRIMARY KEY,
                session_key TEXT NOT NULL,
                is_banned INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Table: bot_messages_log
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bot_messages_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT NOT NULL,
                user_name TEXT,
                user_message TEXT,
                bot_reply TEXT,
                message_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.commit()
        logger.info("SQLite database tables initialized cleanly.")

async def ensure_session(chat_id: str) -> dict:
    chat_id = str(chat_id)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM bot_sessions WHERE chat_id = ?", (chat_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
        
        # Default session_key is chat_id
        session_key = chat_id
        await db.execute("""
            INSERT INTO bot_sessions (chat_id, session_key, is_banned)
            VALUES (?, ?, 0)
        """, (chat_id, session_key))
        await db.commit()
        return {"chat_id": chat_id, "session_key": session_key, "is_banned": 0}

async def is_user_banned(chat_id: str) -> bool:
    chat_id = str(chat_id)
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT is_banned FROM bot_sessions WHERE chat_id = ?", (chat_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return bool(row[0])
            return False

async def reset_session_key(chat_id: str) -> str:
    chat_id = str(chat_id)
    new_session_key = f"{chat_id}_reset_{int(time.time() * 1000)}"
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO bot_sessions (chat_id, session_key) VALUES (?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET session_key = ?
        """, (chat_id, new_session_key, new_session_key))
        await db.commit()
    return new_session_key

async def ban_user(target_chat_id: str):
    target_chat_id = str(target_chat_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO bot_sessions (chat_id, session_key, is_banned)
            VALUES (?, ?, 1)
            ON CONFLICT(chat_id) DO UPDATE SET is_banned = 1
        """, (target_chat_id, target_chat_id))
        await db.commit()

async def log_message(chat_id: str, user_name: str, user_message: str, bot_reply: str):
    chat_id = str(chat_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO bot_messages_log (chat_id, user_name, user_message, bot_reply)
            VALUES (?, ?, ?, ?)
        """, (chat_id, user_name, user_message, bot_reply))
        await db.commit()

async def get_today_report() -> str:
    today_date = datetime.now().strftime("%Y-%m-%d")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM bot_messages_log 
            WHERE DATE(message_date) = DATE('now', 'localtime')
        """) as cursor:
            rows = await cursor.fetchall()

    users = {}
    for r in rows:
        c_id = r["chat_id"]
        if c_id not in users:
            users[c_id] = {"name": r["user_name"] or "Noma'lum", "count": 0}
        users[c_id]["count"] += 1

    user_list = "\n".join([f"• {u['name']} ({c_id}): {u['count']} ta xabar" for c_id, u in users.items()])
    today_formatted = datetime.now().strftime("%d.%m.%Y")
    
    report = (
        f"📊 *Kunlik hisobot — {today_formatted}*\n\n"
        f"👥 Foydalanuvchilar: {len(users)} ta\n"
        f"💬 Jami xabarlar: {len(rows)} ta\n\n"
        "*Foydalanuvchilar roʻyxati:*\n"
        f"{user_list if user_list else 'Bugun hech kim foydalanmadi'}"
    )
    return report

async def get_all_users_report() -> str:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT chat_id, user_name FROM bot_messages_log") as cursor:
            rows = await cursor.fetchall()

    users = {}
    for r in rows:
        c_id = r["chat_id"]
        if c_id not in users:
            users[c_id] = {"name": r["user_name"] or "Noma'lum", "count": 0}
        users[c_id]["count"] += 1

    sorted_users = sorted(users.items(), key=lambda x: x[1]["count"], reverse=True)
    user_list = "\n".join([f"{i+1}. {u['name']} ({c_id}) — {u['count']} ta xabar" for i, (c_id, u) in enumerate(sorted_users)])

    report = (
        "👥 *Foydalanuvchilar roʻyxati*\n\n"
        f"Jami: {len(users)} ta noyob foydalanuvchi\n\n"
        f"{user_list if user_list else 'Hali hech kim foydalanmagan'}"
    )
    return report

async def get_active_chats_for_broadcast() -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT chat_id FROM bot_sessions WHERE is_banned = 0") as cursor:
            rows = await cursor.fetchall()
            return [r["chat_id"] for r in rows]

async def get_conversation_history(session_key: str, limit: int = 20) -> list:
    """Fetches past messages context for the given session key."""
    # session_key is chat_id or chat_id_reset_timestamp
    chat_id = session_key.split("_reset_")[0]
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT user_message, bot_reply FROM bot_messages_log 
            WHERE chat_id = ? ORDER BY id DESC LIMIT ?
        """, (chat_id, limit // 2)) as cursor:
            rows = await cursor.fetchall()
            
    history = []
    # Convert reversed to chronological order
    for r in reversed(rows):
        if r["user_message"]:
            history.append({"role": "user", "content": r["user_message"]})
        if r["bot_reply"]:
            history.append({"role": "assistant", "content": r["bot_reply"]})
    return history
