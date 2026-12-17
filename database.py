import aiosqlite
import json
import os
import time
from config import DB_PATH

DEFAULT_USER = {
    "balance": 5000, "bank": 0, "btc": 0, "farm_btc": 0, "farms": 0,
    "farmslimit": 200, "energy": 10, "opit": 0, "biz": 0, "gb": 0,
    "matter": 0, "matter_business": 0, "matter_biz": 0,
    "boss_power": 1, "totem_level": 1,
    "zhelezo": 0, "zoloto": 0, "almaz": 0, "bizlvl": 0, "nicklimit": 16,
    "rating": 0, "mention": 1, "ban": 0, "timers_hasWorked": 0,
    "timers_bonus": 0, "timers_poxod": 0, "timers_poxod2": 0,
    "timers_hack": 0, "last_energy_at": 0,
    "tag": "", "username": "", "work": 0, "business": 0, "notifications": 1,
    "exp": 1, "level": 1, "referal": None, "promo": 0,
    "transport_car": 0, "transport_yacht": 0, "transport_airplane": 0,
    "transport_helicopter": 0, "realty_home": 0, "realty_apartment": 0,
    "plate": "",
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
    gb INTEGER DEFAULT 0,
    matter INTEGER DEFAULT 0,
    matter_business INTEGER DEFAULT 0,
    matter_biz INTEGER DEFAULT 0,
    boss_power INTEGER DEFAULT 1,
    totem_level INTEGER DEFAULT 1,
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
    timers_hack INTEGER DEFAULT 0,
    tag TEXT,
    username TEXT DEFAULT '',
    work INTEGER DEFAULT 0,
    business INTEGER DEFAULT 0,
    notifications INTEGER DEFAULT 1,
    exp INTEGER DEFAULT 1,
    level INTEGER DEFAULT 1,
    referal INTEGER,
    promo INTEGER DEFAULT 0,
    transport_car INTEGER DEFAULT 0,
    plate TEXT DEFAULT '',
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

FEATURE_TABLES = """
CREATE TABLE IF NOT EXISTS farm_market (
    farm_id INTEGER PRIMARY KEY,
    stock INTEGER NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS farm_runtime (
    user_id INTEGER PRIMARY KEY,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS player_cases (
    user_id INTEGER NOT NULL,
    case_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, case_id)
);
CREATE TABLE IF NOT EXISTS player_printers (
    user_id INTEGER PRIMARY KEY,
    printer_id INTEGER NOT NULL,
    stored REAL NOT NULL DEFAULT 0,
    ink REAL NOT NULL DEFAULT 100,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS planet_progress (
    user_id INTEGER PRIMARY KEY,
    planet_id INTEGER NOT NULL DEFAULT 1,
    completed_level INTEGER NOT NULL DEFAULT 0,
    active_level INTEGER NOT NULL DEFAULT 0,
    finishes_at REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS boss_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL,
    hp INTEGER NOT NULL,
    max_hp INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS boss_damage (
    user_id INTEGER PRIMARY KEY,
    damage INTEGER NOT NULL DEFAULT 0,
    hits INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS player_quests (
    user_id INTEGER NOT NULL,
    quest_id INTEGER NOT NULL,
    progress INTEGER NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, quest_id)
);
CREATE TABLE IF NOT EXISTS player_newbie_path (
    user_id INTEGER NOT NULL,
    step_id INTEGER NOT NULL,
    progress INTEGER NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, step_id)
);
CREATE TABLE IF NOT EXISTS quest_migrations (
    name TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS clothing_auctions (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    item_name TEXT NOT NULL,
    highest_bid INTEGER NOT NULL DEFAULT 0,
    highest_bidder_id INTEGER,
    ends_at REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'
);
CREATE TABLE IF NOT EXISTS player_clothes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    item_name TEXT NOT NULL,
    acquired_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS captcha_challenges (
    user_id INTEGER PRIMARY KEY,
    question TEXT NOT NULL,
    answer INTEGER NOT NULL,
    expires_at REAL NOT NULL
);
"""

# Timers are stored as absolute unix timestamps (0 = not active), so that
# cooldowns survive bot restarts instead of being lost with in-memory tasks.
TIMER_COLUMNS = {
    "timers_bonus": 86400,
    "timers_poxod": 3600,
    "timers_poxod2": 86400,
    "timers_hasWorked": 600,
    "timers_hack": 300,
    "timers_safe": 1800,
    "timers_dice": 60,
    "timers_doublebonus": 1800,
}

ENERGY_MAX = 10
ENERGY_REGEN_SECONDS = 300

DEFAULT_SETTINGS = {
    "auction_enabled": False,
    "promo_enabled": False,
    "promo_used": 0,
    "promo_limit": 100,
    "promo_type": "balance",
    "promo_value": 1000000,
}

async def init_db():
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_TABLE)
        cursor = await db.execute("PRAGMA table_info(users)")
        columns = {row[1] for row in await cursor.fetchall()}
        for column, definition in {
            "timers_hack": "INTEGER DEFAULT 0",
            "gb": "INTEGER DEFAULT 0",
            "matter": "INTEGER DEFAULT 0",
            "matter_business": "INTEGER DEFAULT 0",
            "matter_biz": "INTEGER DEFAULT 0",
            "boss_power": "INTEGER DEFAULT 1",
            "totem_level": "INTEGER DEFAULT 1",
            "plate": "TEXT DEFAULT ''",
            "username": "TEXT DEFAULT ''",
        }.items():
            if column not in columns:
                await db.execute(
                    "ALTER TABLE users ADD COLUMN {} {}".format(column, definition)
                )
        for column in TIMER_COLUMNS:
            if column not in columns:
                await db.execute(
                    "ALTER TABLE users ADD COLUMN {} INTEGER DEFAULT 0".format(column)
                )
        if "last_energy_at" not in columns:
            await db.execute(
                "ALTER TABLE users ADD COLUMN last_energy_at INTEGER DEFAULT 0"
            )
        # Older rows stored 1 as "timer active" without any deadline.
        # Reset those to 0 so cooldowns work correctly after this update.
        expired_flags = ", ".join(
            "{} = CASE WHEN {} > 1000000000 THEN {} ELSE 0 END".format(
                column, column, column
            )
            for column in TIMER_COLUMNS
        )
        await db.execute("UPDATE users SET " + expired_flags)
        await db.executescript(FEATURE_TABLES)
        cursor = await db.execute(
            "SELECT 1 FROM quest_migrations WHERE name = ?",
            ("quest_catalog_2026_12",),
        )
        if not await cursor.fetchone():
            await db.execute("DELETE FROM player_quests WHERE quest_id >= 9")
            await db.execute(
                "INSERT INTO quest_migrations (name) VALUES (?)",
                ("quest_catalog_2026_12",),
            )
        now = time.time()
        for farm_id, stock in ((1, 276113), (2, 338450), (3, 65175),
                               (4, 3583), (5, 0), (6, 0)):
            await db.execute(
                "INSERT OR IGNORE INTO farm_market (farm_id, stock, updated_at) "
                "VALUES (?, ?, ?)",
                (farm_id, stock, now),
            )
        await db.execute(
            "INSERT OR IGNORE INTO boss_state (id, name, hp, max_hp) "
            "VALUES (1, 'Материалыч', 100000, 100000)"
        )
        await db.execute(
            "INSERT OR IGNORE INTO farm_runtime (user_id, updated_at) "
            "SELECT id, ? FROM users WHERE misc_farm > 0 AND farms > 0",
            (now,),
        )
        await db.execute(
            "CREATE TABLE IF NOT EXISTS bot_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        for key, value in DEFAULT_SETTINGS.items():
            await db.execute(
                "INSERT OR IGNORE INTO bot_settings (key, value) VALUES (?, ?)",
                (key, json.dumps(value)),
            )
        await db.commit()

async def get_settings():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT key, value FROM bot_settings")
        rows = await cursor.fetchall()
        return {key: json.loads(value) for key, value in rows}

async def set_setting(key, value):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO bot_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )
        await db.commit()

async def reset_user_promos():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET promo = 0")
        await db.commit()

async def transfer_gb(sender_id, recipient_id, amount):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        cursor = await db.execute(
            "UPDATE users SET gb = gb - ? WHERE id = ? AND gb >= ?",
            (amount, sender_id, amount),
        )
        if cursor.rowcount != 1:
            await db.rollback()
            return False
        cursor = await db.execute(
            "UPDATE users SET gb = gb + ? WHERE id = ?",
            (amount, recipient_id),
        )
        if cursor.rowcount != 1:
            await db.rollback()
            return False
        await db.commit()
        return True


async def transfer_balance(sender_id, recipient_id, amount):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        cursor = await db.execute(
            "UPDATE users SET balance = balance - ? WHERE id = ? AND balance >= ?",
            (amount, sender_id, amount),
        )
        if cursor.rowcount != 1:
            await db.rollback()
            return False
        cursor = await db.execute(
            "UPDATE users SET balance = balance + ? WHERE id = ?",
            (amount, recipient_id),
        )
        if cursor.rowcount != 1:
            await db.rollback()
            return False
        await db.commit()
        return True

async def adjust_balance_by_uid(uid, amount):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        cursor = await db.execute(
            "SELECT id, balance FROM users WHERE uid = ?", (uid,)
        )
        row = await cursor.fetchone()
        if not row:
            await db.rollback()
            return None
        user_id, balance = row
        new_balance = balance + amount
        if new_balance < 0:
            await db.rollback()
            return False
        await db.execute(
            "UPDATE users SET balance = ? WHERE id = ?",
            (new_balance, user_id),
        )
        await db.commit()
        return new_balance

async def get_user(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = await cur.fetchone()
        return dict(row) if row else None

async def create_user(user_id, tag, reg_date, referal=None):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        count = (await cur.fetchone())[0]
        uid = count + 1
        await db.execute(
            """INSERT INTO users (id, uid, tag, regDate, settings_firstmsg, referal)
               VALUES (?, ?, ?, ?, 1, ?)""",
            (user_id, uid, tag, reg_date, referal)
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

def timer_active(user, column):
    """Return True while a stored deadline is still in the future."""
    deadline = (user.get(column) or 0) if isinstance(user, dict) else 0
    return deadline > time.time()


def timer_left(user, column):
    """Seconds left before the cooldown expires (0 when inactive)."""
    deadline = (user.get(column) or 0) if isinstance(user, dict) else 0
    return max(0, int(deadline - time.time()))


async def set_timer(user_id, column, seconds):
    """Store an absolute cooldown deadline and return it."""
    if column not in TIMER_COLUMNS:
        raise ValueError("unknown timer column: " + column)
    deadline = time.time() + seconds
    await update_user(user_id, **{column: deadline})
    return deadline


async def clear_timer(user_id, column):
    if column not in TIMER_COLUMNS:
        raise ValueError("unknown timer column: " + column)
    await update_user(user_id, **{column: 0})


def regen_energy(user):
    """Energy regenerates 1 point per ENERGY_REGEN_SECONDS based on wall clock.

    Returns updates dict to persist (empty if nothing changed).
    """
    now = time.time()
    energy = user.get("energy") or 0
    last = user.get("last_energy_at") or 0
    if energy >= ENERGY_MAX:
        return {}
    if last <= 0:
        last = now
    gained = int((now - last) // ENERGY_REGEN_SECONDS)
    if gained <= 0:
        return {}
    new_energy = min(ENERGY_MAX, energy + gained)
    updates = {"energy": new_energy}
    if new_energy >= ENERGY_MAX:
        updates["last_energy_at"] = now
    else:
        updates["last_energy_at"] = last + gained * ENERGY_REGEN_SECONDS
    return updates


async def get_user_by_uid(uid):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE uid = ?", (uid,))
        row = await cur.fetchone()
        return dict(row) if row else None