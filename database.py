import aiosqlite
import json
from config import DB_PATH

DEFAULT_USER = {
    "balance": 5000, "bank": 0, "btc": 0, "farm_btc": 0, "farms": 0,
    "farmslimit": 200, "energy": 10, "opit": 0, "biz": 0,
    "zhelezo": 0, "zoloto": 0, "almaz": 0, "bizlvl": 0, "nicklimit": 16,
    "rating": 0, "mention": 1, "ban": 0, "timers_hasWorked": 0,
    "timers_bonus": 0, "timers_poxod": 0, "timers_poxod2": 0,
    "tag": "", "work": 0, "business": 0, "notifications": 1,
    "exp": 1, "level": 1, "referal": None, "promo": 0,
    "transport_car": 0, "transport_yacht": 0, "transport_airplane": 0,
    "transport_helicopter": 0, "realty_home": 0, "realty_apartment": 0,
    "misc_phone": 0, "misc_farm": 0, "misc_pet": 0,
    "settings_firstmsg": 1, "settings_adm": 0, "settings_trade": 1,
    "settings_old": 0, "settings_limit": 1000000,
    "pet_lvl": 0, "pet_poterl": 0, "marriage_partner": 0,
    "marriage_requests": "[]", "uid": 0, "regDate": ""
}

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    uid INTEGER,
    balance INTEGER DEFAULT 5000,
    bank INTEGER DEFAULT 0,
    btc INTEGER DEFAULT 0,
    farm_btc INTEGER DEFAULT 0,
    farms INTEGER DEFAULT 0,
    farmslimit INTEGER DEFAULT 200,
    energy INTEGER DEFAULT 10,
    opit INTEGER DEFAULT 0,
    biz INTEGER DEFAULT 0,
    zhelezo INTEGER DEFAULT 0,
    zoloto INTEGER DEFAULT 0,
    almaz INTEGER DEFAULT 0,
    bizlvl INTEGER DEFAULT 0,
    nicklimit INTEGER DEFAULT 16,
    rating INTEGER DEFAULT 0,
    regDate TEXT,
    mention INTEGER DEFAULT 1,
    ban INTEGER DEFAULT 0,
    timers_hasWorked INTEGER DEFAULT 0,
    timers_bonus INTEGER DEFAULT 0,
    timers_poxod INTEGER DEFAULT 0,
    timers_poxod2 INTEGER DEFAULT 0,
    tag TEXT,
    work INTEGER DEFAULT 0,
    business INTEGER DEFAULT 0,
    notifications INTEGER DEFAULT 1,
    exp INTEGER DEFAULT 1,
    level INTEGER DEFAULT 1,
    referal INTEGER,
    promo INTEGER DEFAULT 0,
    transport_car INTEGER DEFAULT 0,
    transport_yacht INTEGER DEFAULT 0,
    transport_airplane INTEGER DEFAULT 0,
    transport_helicopter INTEGER DEFAULT 0,
    realty_home INTEGER DEFAULT 0,
    realty_apartment INTEGER DEFAULT 0,
    misc_phone INTEGER DEFAULT 0,
    misc_farm INTEGER DEFAULT 0,
    misc_pet INTEGER DEFAULT 0,
    settings_firstmsg INTEGER DEFAULT 1,
    settings_adm INTEGER DEFAULT 0,
    settings_trade INTEGER DEFAULT 1,
    settings_old INTEGER DEFAULT 0,
    settings_limit INTEGER DEFAULT 1000000,
    pet_lvl INTEGER DEFAULT 0,
    pet_poterl INTEGER DEFAULT 0,
    marriage_partner INTEGER DEFAULT 0,
    marriage_requests TEXT DEFAULT '[]'
);
"""

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_TABLE)
        await db.commit()

async def get_user(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = await cur.fetchone()
        return dict(row) if row else None

async def create_user(user_id, tag, reg_date):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        count = (await cur.fetchone())[0]
        uid = count + 1
        await db.execute(
            """INSERT INTO users (id, uid, tag, regDate, settings_firstmsg)
               VALUES (?, ?, ?, ?, 1)""",
            (user_id, uid, tag, reg_date)
        )
        await db.commit()
        return await get_user(user_id)

async def update_user(user_id, **kwargs):
    if not kwargs:
        return
    fields = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [user_id]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE users SET {fields} WHERE id = ?", values)
        await db.commit()

async def get_all_users():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users")
        rows = await cur.fetchall()
        return [dict(r) for r in rows]

async def get_user_by_uid(uid):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE uid = ?", (uid,))
        row = await cur.fetchone()
        return dict(row) if row else None