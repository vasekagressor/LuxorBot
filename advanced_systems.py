import random
import time
from datetime import datetime
from html import escape as html_escape

import aiosqlite
from aiogram import F
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import database as db
from data import FARMS
from utils import sp


PRINTERS = [
    {"name": "Canon PIXMA", "price": 10000000, "income": 125000},
    {"name": "HP OfficeJet Pro", "price": 50000000, "income": 550000},
    {"name": "Xerox Phaser 7800DN", "price": 400000000, "income": 4250000},
    {"name": "Epson SureLab", "price": 1000000000, "income": 10500000},
    {"name": "HP Color LaserJet", "price": 220000000000, "income": 2300000000},
]

CASES = {
    1: {"name": "Сюрприз Кейс", "price": 50000000, "currency": "balance"},
    2: {"name": "Платинум Кейс", "price": 3000000000, "currency": "balance"},
    3: {"name": "Донат Кейс", "price": 15000, "currency": "gb"},
    4: {"name": "Кейс «Безлимит»", "price": 0, "currency": "event"},
}

PLANETS = [
    {"name": "Марс", "distance": "78 млн. км", "base_cost": 1725781250},
    {"name": "Сатурн", "distance": "1277 млн. км", "base_cost": 127700000000},
    {"name": "Нептун", "distance": "4300 млн. км", "base_cost": 638500000000},
    {"name": "Плутон", "distance": "5900 млн. км", "base_cost": 957750000000},
    {"name": "Церера", "distance": "413 млн. км", "base_cost": 1436625000000},
    {"name": "Эрида", "distance": "10100 млн. км", "base_cost": 2154937500000},
    {"name": "Хаумеа", "distance": "6500 млн. км", "base_cost": 3232406250000},
    {"name": "Макемаке", "distance": "6850 млн. км", "base_cost": 4848609375000},
    {"name": "Гонггонг", "distance": "10100 млн. км", "base_cost": 7272914062500},
    {"name": "Квавар", "distance": "6500 млн. км", "base_cost": 10909371093750},
    {"name": "Седна", "distance": "12800 млн. км", "base_cost": 16364056640625},
    {"name": "Орк", "distance": "5900 млн. км", "base_cost": 24546084960937},
    {"name": "Салация", "distance": "6300 млн. км", "base_cost": 36819127441405},
]
NEPTUNE_PLANET_ID = next(
    index for index, planet in enumerate(PLANETS, 1) if planet["name"] == "Нептун"
)

QUESTS = [
    ("Выиграйте в трейде 3 раза подряд", 3, 1000000, True, "balance"),
    ("Угадайте стаканчик 3 раза подряд", 3, 5000000, True, "balance"),
    ("Выиграйте в казино 8 раз подряд", 8, 50000000, True, "balance"),
    ("Угадайте в кубике 5 раз подряд", 5, 100000000, True, "balance"),
    ("Снять с бизнеса 50 раз подряд", 50, 100000000, True, "balance"),
    ("Снять с фермы 100 раз подряд", 100, 500000000, True, "balance"),
    ("Открыть 1000 любых кейсов", 1000, 1000000000, False, "balance"),
    ("Перевести деньги другим игрокам 50 раз", 50, 10000000000, False, "balance"),
    ("Улучшить тотем до 50 уровня", 50, 500000000000, False, "balance"),
    ("Заработать 1.000.000 опыта", 1000000, 500000000000, False, "balance"),
    ("Выиграть в гонках 10 раз подряд", 10, 250000000000, True, "balance"),
    ("Выиграть торги за одежду в аукционе", 1, 10000, False, "gb"),
    ("Нанести боссу 20.000 урона", 20000, 15000, False, "gb"),
    ("Нанести боссу 250.000 урона", 250000, 100000, False, "gb"),
    ("Пройти капчу от бота", 1, 2500, False, "gb"),
]

NEWBIE_PATH = (
    {"id": 1, "title": "Открой свой профиль", "action": "Профиль", "target": 1, "reward": 5000},
    {"id": 2, "title": "Получи ежедневный бонус", "action": "Бонус", "target": 1, "reward": 5000},
    {"id": 3, "title": "Устройся на первую работу", "action": "Работа 1", "target": 1, "reward": 5000},
    {"id": 4, "title": "Отработай первую смену", "action": "Работать", "target": 1, "reward": 15000},
    {"id": 5, "title": "Добудь железо", "action": "Копать железо", "target": 1, "reward": 5000},
    {"id": 6, "title": "Положи 1.000$ в банк", "action": "Банк [сумма]", "target": 1000, "reward": 10000},
)

BOSS_NAMES = ("Материалыч", "Багет", "Дон Педро")
FARM_STOCK_ADDITIONS = {1: 5000, 2: 2500, 3: 500, 4: 50, 5: 5, 6: 2}
FARM_STOCK_LIMITS = {1: 276113, 2: 338450, 3: 65175, 4: 3583, 5: 100, 6: 50}


def _normalized_text():
    return F.text.func(lambda text: text.lower() if text else text)


async def _get_case_count(user_id, case_id):
    async with aiosqlite.connect(db.DB_PATH) as connection:
        cursor = await connection.execute(
            "SELECT quantity FROM player_cases WHERE user_id = ? AND case_id = ?",
            (user_id, case_id),
        )
        row = await cursor.fetchone()
        return row[0] if row else 0


async def _farm_market_rows():
    now = time.time()
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT farm_id, stock, updated_at FROM farm_market"
        )
        rows = await cursor.fetchall()
        result = {}
        for farm_id, stock, updated_at in rows:
            periods = int((now - updated_at) // 600)
            if periods > 0:
                addition = min(
                    FARM_STOCK_ADDITIONS[farm_id] * periods,
                    FARM_STOCK_LIMITS[farm_id] - stock,
                )
                stock += max(0, addition)
                await connection.execute(
                    "UPDATE farm_market SET stock = ?, updated_at = ? WHERE farm_id = ?",
                    (stock, now, farm_id),
                )
            result[farm_id] = stock
        await connection.commit()
        return result


async def _farm_accrual(connection, user_id, farm_id, quantity, now):
    cursor = await connection.execute(
        "SELECT updated_at FROM farm_runtime WHERE user_id = ?", (user_id,)
    )
    row = await cursor.fetchone()
    if not row:
        await connection.execute(
            "INSERT INTO farm_runtime (user_id, updated_at) VALUES (?, ?)",
            (user_id, now),
        )
        return 0.0
    elapsed = max(0.0, now - row[0])
    rate = FARMS[farm_id - 1]["rate"]
    income = elapsed * rate * quantity / 3600
    await connection.execute(
        "UPDATE farm_runtime SET updated_at = ? WHERE user_id = ?",
        (now, user_id),
    )
    return income


async def record_farm_sale(user_id, farm_id, quantity):
    if farm_id < 1 or farm_id > len(FARMS) or quantity < 1:
        return
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute(
            "UPDATE farm_market SET stock = MIN(stock + ?, ?) WHERE farm_id = ?",
            (quantity, FARM_STOCK_LIMITS[farm_id], farm_id),
        )
        await connection.execute(
            "DELETE FROM farm_runtime WHERE user_id = ?", (user_id,)
        )
        await connection.commit()


async def record_quest(user_id, quest_id, amount=1, success=True, absolute=False):
    if quest_id < 1 or quest_id > len(QUESTS) or amount < 0:
        return False
    _, target, reward, streak, currency = QUESTS[quest_id - 1]
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT progress, completed FROM player_quests "
            "WHERE user_id = ? AND quest_id = ?",
            (user_id, quest_id),
        )
        row = await cursor.fetchone()
        progress, completed = row if row else (0, 0)
        if completed:
            await connection.commit()
            return True
        if streak and not success:
            progress = 0
        elif success:
            progress = max(progress, amount) if absolute else progress + amount
        if progress >= target:
            progress = target
            completed = 1
            reward_column = "gb" if currency == "gb" else "balance"
            await connection.execute(
                "UPDATE users SET {} = {} + ? WHERE id = ?".format(
                    reward_column, reward_column
                ),
                (reward, user_id),
            )
        await connection.execute(
            "INSERT INTO player_quests (user_id, quest_id, progress, completed) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(user_id, quest_id) DO UPDATE SET "
            "progress = excluded.progress, completed = excluded.completed",
            (user_id, quest_id, progress, completed),
        )
        await connection.commit()
    return bool(completed)


async def _settle_expired_auction(now=None):
    now = time.time() if now is None else now
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT item_name, highest_bid, highest_bidder_id, ends_at, status "
            "FROM clothing_auctions WHERE id = 1"
        )
        auction = await cursor.fetchone()
        if not auction or auction[4] != "active" or auction[3] > now:
            await connection.rollback()
            return None
        item_name, highest_bid, winner_id, _, _ = auction
        if winner_id is not None:
            await connection.execute(
                "INSERT INTO player_clothes (user_id, item_name, acquired_at) "
                "VALUES (?, ?, ?)",
                (winner_id, item_name, now),
            )
        await connection.execute(
            "UPDATE clothing_auctions SET status = 'completed' "
            "WHERE id = 1 AND status = 'active'",
        )
        await connection.commit()
    if winner_id is not None:
        await record_quest(winner_id, 12)
    return {
        "item_name": item_name,
        "highest_bid": highest_bid,
        "winner_id": winner_id,
    }


async def cancel_active_auction():
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT highest_bid, highest_bidder_id FROM clothing_auctions "
            "WHERE id = 1 AND status = 'active'"
        )
        auction = await cursor.fetchone()
        if not auction:
            await connection.rollback()
            return False
        highest_bid, bidder_id = auction
        if bidder_id is not None:
            await connection.execute(
                "UPDATE users SET balance = balance + ? WHERE id = ?",
                (highest_bid, bidder_id),
            )
        await connection.execute(
            "UPDATE clothing_auctions SET status = 'cancelled' "
            "WHERE id = 1 AND status = 'active'"
        )
        await connection.commit()
    return True


async def claim_returning_bonus(user_id):
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT settings_old FROM users WHERE id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        if not row or row[0]:
            await connection.rollback()
            return False
        await connection.execute(
            "UPDATE users SET settings_old = 1, gb = gb + 5000 WHERE id = ?",
            (user_id,),
        )
        await connection.execute(
            "INSERT INTO player_cases (user_id, case_id, quantity) VALUES (?, 2, 5) "
            "ON CONFLICT(user_id, case_id) DO UPDATE SET quantity = quantity + 5",
            (user_id,),
        )
        await connection.commit()
        return True


async def get_newbie_path_text(user_id):
    async with aiosqlite.connect(db.DB_PATH) as connection:
        cursor = await connection.execute(
            "SELECT step_id, progress, completed FROM player_newbie_path "
            "WHERE user_id = ?",
            (user_id,),
        )
        progress_by_step = {
            step_id: (progress, completed)
            for step_id, progress, completed in await cursor.fetchall()
        }

    completed_count = sum(
        progress_by_step.get(step["id"], (0, 0))[1]
        for step in NEWBIE_PATH
    )
    lines = []
    for step in NEWBIE_PATH:
        progress, completed = progress_by_step.get(step["id"], (0, 0))
        if completed:
            lines.append(
                f"✅ {step['id']}. {step['title']} — награда получена"
            )
        else:
            lines.append(
                f"▫️ {step['id']}. {step['title']} "
                f"({min(progress, step['target'])}/{step['target']})\n"
                f"   Выполни: «{step['action']}»"
            )
    return (
        f"🛤 Путь новичка — {completed_count}/{len(NEWBIE_PATH)} этапов\n"
        "Выполняй задания и получай награды:\n\n"
        + "\n".join(lines)
    )


async def record_newbie_step(user_id, step_id, amount=1):
    step = next((item for item in NEWBIE_PATH if item["id"] == step_id), None)
    if not step or amount <= 0:
        return None

    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT progress, completed FROM player_newbie_path "
            "WHERE user_id = ? AND step_id = ?",
            (user_id, step_id),
        )
        row = await cursor.fetchone()
        if row and row[1]:
            await connection.rollback()
            return None

        old_progress = row[0] if row else 0
        progress = min(step["target"], old_progress + amount)
        completed = int(progress >= step["target"])
        await connection.execute(
            "INSERT INTO player_newbie_path (user_id, step_id, progress, completed) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, step_id) DO UPDATE SET "
            "progress = excluded.progress, completed = excluded.completed",
            (user_id, step_id, progress, completed),
        )
        if completed:
            cursor = await connection.execute(
                "UPDATE users SET balance = balance + ? WHERE id = ?",
                (step["reward"], user_id),
            )
            if cursor.rowcount != 1:
                await connection.rollback()
                raise LookupError("Newbie path user does not exist")
        await connection.commit()

    if completed:
        return (
            f"🎉 Этап пути новичка выполнен: «{step['title']}»!\n"
            f"🎁 Награда: +{sp(step['reward'])}$"
        )
    return (
        f"🛤 Прогресс пути новичка: "
        f"{progress}/{step['target']} — «{step['title']}»."
    )


async def _get_printer_state(user_id):
    now = time.time()
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute("BEGIN IMMEDIATE")
        cursor = await connection.execute(
            "SELECT printer_id, stored, ink, updated_at FROM player_printers "
            "WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        if not row:
            await connection.commit()
            return None
        printer_id, stored, ink, updated_at = row
        elapsed_hours = max(0.0, now - updated_at) / 3600
        working_hours = min(elapsed_hours, max(0.0, ink))
        stored += PRINTERS[printer_id - 1]["income"] * working_hours
        ink = max(0.0, ink - elapsed_hours)
        await connection.execute(
            "UPDATE player_printers SET stored = ?, ink = ?, updated_at = ? "
            "WHERE user_id = ?",
            (stored, ink, now, user_id),
        )
        await connection.commit()
        return printer_id, stored, ink


async def _planet_state(user_id):
    async with aiosqlite.connect(db.DB_PATH) as connection:
        await connection.execute(
            "INSERT OR IGNORE INTO planet_progress (user_id) VALUES (?)",
            (user_id,),
        )
        cursor = await connection.execute(
            "SELECT planet_id, completed_level, active_level, finishes_at "
            "FROM planet_progress WHERE user_id = ?",
            (user_id,),
        )
        state = await cursor.fetchone()
        await connection.commit()
        return state


def _planet_message(planet_id, completed, active, finishes_at):
    now = time.time()
    if planet_id > len(PLANETS):
        return "ты уже изучил все доступные планеты. 🌌"
    planet = PLANETS[planet_id - 1]
    if active and finishes_at > now:
        remaining = int(finishes_at - now)
        hours, minutes = divmod(remaining // 60, 60)
        elapsed = max(0, int((active * 21600) - remaining))
        elapsed_hours, elapsed_minutes = divmod(elapsed // 60, 60)
        done = active - 1
        return (
            f"твоя планета:\n📖 Название: {planet['name']}\n"
            f"🚀 Расстояние: {planet['distance']}\n🔭 Прогресс: {done}/10\n"
            f"🛰 Изучается уровень {active}/10\n"
            f"⏱ Прошло: {elapsed_hours} ч. {elapsed_minutes} мин.\n"
            f"⏳ Осталось: {hours} ч. {minutes} мин.\n"
            f"📅 Завершится: {datetime.fromtimestamp(finishes_at).strftime('%d.%m.%Y в %H:%M')}"
        )
    next_level = completed + 1
    if active:
        return (
            f"уровень {active}/10 планеты «{planet['name']}» завершён. ✅\n"
            f"📖 Название: {planet['name']}\n🚀 Расстояние: {planet['distance']}\n"
            f"🔭 Прогресс: {completed}/10\n✅ Можно начать уровень {next_level}/10.\n"
            f"💸 Цена: {sp(planet['base_cost'] * next_level)}$\n"
            'Отправь «планета изучить», чтобы начать.'
        )
    return (
        f"планета «{planet['name']}»\n🚀 Расстояние: {planet['distance']}\n"
        f"🔭 Прогресс: {completed}/10\n✅ Доступен уровень {next_level}/10.\n"
        f"💸 Цена: {sp(planet['base_cost'] * next_level)}$\n"
        'Отправь «планета изучить», чтобы начать изучение.'
    )


def _planet_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🌌 Список планет",
                    callback_data="menu:run:planets",
                ),
                InlineKeyboardButton(
                    text="🔭 Статус",
                    callback_data="menu:run:planet_status",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🚀 Исследовать",
                    callback_data="menu:run:planet_start",
                ),
                InlineKeyboardButton(
                    text="🧭 Все команды",
                    callback_data="menu:home",
                ),
            ],
        ]
    )


def register_system_handlers(dispatcher):
    command_text = _normalized_text()

    @dispatcher.message(command_text.regexp(r"^фермы(?:\s+\d+)?(?:\s+\d+)?$"))
    async def cmd_farms(message, user):
        parts = message.text.lower().split()
        if len(parts) == 1:
            stocks = await _farm_market_rows()
            lines = []
            for farm in FARMS:
                lines.append(
                    f"🎒 {farm['id']}. {farm['name']} "
                    f"{farm['rate']}฿/час ({sp(farm['cost'])}$)\n"
                    f"🛒 В наличии: {sp(stocks.get(farm['id'], 0))} шт."
                )
            await message.reply(
                "майнинг фермы:\n" + "\n".join(lines)
                + '\n💰 Купить: "Фермы [номер] [кол-во]"'
                + "\n🌱 Новые фермы появляются на рынке каждые 10 минут."
            )
            return

        farm_id = int(parts[1])
        quantity = int(parts[2]) if len(parts) == 3 else 1
        if farm_id < 1 or farm_id > len(FARMS) or quantity < 1:
            await message.reply("укажите корректный номер и количество ферм. ❌")
            return
        farm = FARMS[farm_id - 1]
        if farm_id == 6:
            planet = await _planet_state(user["id"])
            if planet[0] <= NEPTUNE_PLANET_ID:
                await message.reply(
                    'эти фермы Вам недоступны! Изучите полностью планету "Нептун".'
                )
                return

        now = time.time()
        async with aiosqlite.connect(db.DB_PATH) as connection:
            await connection.execute("BEGIN IMMEDIATE")
            cursor = await connection.execute(
                "SELECT balance, misc_farm, farms FROM users WHERE id = ?",
                (user["id"],),
            )
            row = await cursor.fetchone()
            balance, current_farm, current_count = row
            if current_farm and current_farm != farm_id:
                await connection.rollback()
                await message.reply(
                    "у тебя уже есть фермы другой модели. Сначала продай их, чтобы купить новые."
                )
                return
            if current_count + quantity > user["farmslimit"]:
                await connection.rollback()
                await message.reply("вы достигли лимита ферм. 😒")
                return
            stock_cursor = await connection.execute(
                "SELECT stock FROM farm_market WHERE farm_id = ?", (farm_id,)
            )
            stock_row = await stock_cursor.fetchone()
            stock = stock_row[0] if stock_row else 0
            if stock < quantity:
                await connection.rollback()
                await message.reply("фермы этой модели закончились на складе. Дождись пополнения.")
                return
            total = farm["cost"] * quantity
            if balance < total:
                await connection.rollback()
                await message.reply(f"недостаточно денег. Нужно {sp(total)}$ 😒")
                return
            await connection.execute(
                "UPDATE users SET balance = balance - ?, misc_farm = ?, farms = ? "
                "WHERE id = ?",
                (total, farm_id, current_count + quantity, user["id"]),
            )
            await connection.execute(
                "UPDATE farm_market SET stock = stock - ? WHERE farm_id = ?",
                (quantity, farm_id),
            )
            await connection.execute(
                "INSERT OR IGNORE INTO farm_runtime (user_id, updated_at) VALUES (?, ?)",
                (user["id"], now),
            )
            await connection.commit()
        await message.reply(
            f"вы купили {farm['name']} (x{quantity}) за {sp(total)}$"
            f"\n💰 Баланс: {sp(balance - total)}$"
        )

    @dispatcher.message(command_text.regexp(r"^(?:🔋\s*)?ферма(?:\s+\d+)?$"))
    async def cmd_farm(message, user):
        if not user["misc_farm"] or not user["farms"]:
            await record_quest(user["id"], 6, success=False)
            await message.reply("у Вас нет майнинговых ферм. 😒")
            return
        farm = FARMS[user["misc_farm"] - 1]
        parts = message.text.lower().split()
        if parts[0].startswith("🔋"):
            parts = parts[1:]
        now = time.time()
        async with aiosqlite.connect(db.DB_PATH) as connection:
            await connection.execute("BEGIN IMMEDIATE")
            accrued = await _farm_accrual(
                connection, user["id"], user["misc_farm"], user["farms"], now
            )
            stored = float(user["farm_btc"] or 0) + accrued
            if len(parts) > 1:
                await connection.execute(
                    "UPDATE users SET farm_btc = ? WHERE id = ?",
                    (stored, user["id"]),
                )
                await connection.commit()
                await message.reply(
                    f"информация о ферме:\n🔋 Майнинг фермы {farm['name']} "
                    f"({user['farms']} шт.)\n⏳ Фермы добывают "
                    f"{farm['rate'] * user['farms']:.3f}฿/час\n"
                    f"👛 На балансе ферм: {stored:.3f}฿"
                )
                return
            collected = int(stored)
            await connection.execute(
                "UPDATE users SET btc = btc + ?, farm_btc = ? WHERE id = ?",
                (collected, stored - collected, user["id"]),
            )
            await connection.commit()
        if collected:
            await message.reply(
                f"вы собрали со своих ферм {collected:,}฿".replace(",", ".")
            )
            await record_quest(user["id"], 6)
        else:
            await record_quest(user["id"], 6, success=False)
            await message.reply(
                f"ферма {farm['name']} добывает {farm['rate'] * user['farms']:.3f}฿/час."
            )

    @dispatcher.message(command_text.regexp(r"^принтеры(?:\s+\d+)?$"))
    async def cmd_printers(message, user):
        state = await _get_printer_state(user["id"])
        if len(message.text.split()) == 1:
            if state:
                printer = PRINTERS[state[0] - 1]
                await message.reply(
                    f"информация «{printer['name']}»:\n"
                    f"💸 Печатает {sp(printer['income'])}$/час\n"
                    f"💰 Напечатал: {sp(int(state[1]))}$\n"
                    f"🏧 Можно снять: {sp(int(state[1]))}$\n"
                    f"🎨 Осталось картриджа: {state[2]:.0f}%\n"
                    'Для заправки: «Принтер заправить»; для снятия: «Принтер снять».'
                )
                return
            lines = [
                f"🖨 {index}. {printer['name']}: {sp(printer['income'])}$/час "
                f"({sp(printer['price'])}$)"
                for index, printer in enumerate(PRINTERS, 1)
            ]
            await message.reply(
                "денежные принтеры:\n" + "\n".join(lines)
                + '\n🛒 Для покупки введите "Принтеры [номер]"'
            )
            return

        printer_id = int(message.text.split()[1])
        if state:
            printer = PRINTERS[state[0] - 1]
            await message.reply(
                f"информация «{printer['name']}»:\n"
                f"💸 Печатает {sp(printer['income'])}$/час\n"
                f"💰 Напечатал: {sp(int(state[1]))}$\n"
                f"🏧 Можно снять: {sp(int(state[1]))}$\n"
                f"🎨 Осталось картриджа: {state[2]:.0f}%"
            )
            return
        if printer_id < 1 or printer_id > len(PRINTERS):
            await message.reply("укажите существующий принтер. ❌")
            return

        printer = PRINTERS[printer_id - 1]
        async with aiosqlite.connect(db.DB_PATH) as connection:
            await connection.execute("BEGIN IMMEDIATE")
            cursor = await connection.execute(
                "UPDATE users SET balance = balance - ? WHERE id = ? AND balance >= ?",
                (printer["price"], user["id"], printer["price"]),
            )
            if cursor.rowcount != 1:
                await connection.rollback()
                await message.reply("недостаточно денег для покупки принтера. ❌")
                return
            await connection.execute(
                "INSERT INTO player_printers "
                "(user_id, printer_id, stored, ink, updated_at) VALUES (?, ?, 0, 100, ?)",
                (user["id"], printer_id, time.time()),
            )
            await connection.commit()
        await message.reply(
            f"вы купили «{printer['name']}» за {sp(printer['price'])}$ 🙂"
        )

    @dispatcher.message(command_text.regexp(r"^принтер(?:\s+(снять|заправить))?$"))
    async def cmd_printer(message, user):
        state = await _get_printer_state(user["id"])
        if not state:
            await message.reply("у вас нет денежного принтера. Купите его командой «Принтеры».")
            return
        action = message.text.lower().split(maxsplit=1)
        action = action[1] if len(action) > 1 else ""
        printer_id, stored, ink = state
        printer = PRINTERS[printer_id - 1]
        if action == "снять":
            amount = int(stored)
            async with aiosqlite.connect(db.DB_PATH) as connection:
                await connection.execute("BEGIN IMMEDIATE")
                await connection.execute(
                    "UPDATE users SET balance = balance + ? WHERE id = ?",
                    (amount, user["id"]),
                )
                await connection.execute(
                    "UPDATE player_printers SET stored = stored - ? WHERE user_id = ?",
                    (amount, user["id"]),
                )
                await connection.commit()
            await message.reply(f"вы сняли с принтера {sp(amount)}$ 🏧")
            return
        if action == "заправить":
            refill_cost = max(1, printer["price"] // 10)
            async with aiosqlite.connect(db.DB_PATH) as connection:
                await connection.execute("BEGIN IMMEDIATE")
                cursor = await connection.execute(
                    "UPDATE users SET balance = balance - ? "
                    "WHERE id = ? AND balance >= ?",
                    (refill_cost, user["id"], refill_cost),
                )
                if cursor.rowcount != 1:
                    await connection.rollback()
                    await message.reply(
                        f"недостаточно денег. Заправка стоит {sp(refill_cost)}$."
                    )
                    return
                await connection.execute(
                    "UPDATE player_printers SET ink = 100, updated_at = ? "
                    "WHERE user_id = ?",
                    (time.time(), user["id"]),
                )
                await connection.commit()
            await message.reply(
                f"принтер заправлен. 🎨 Потрачено {sp(refill_cost)}$."
            )
            return
        await message.reply(
            f"ваш принтер «{printer['name']}» печатает {sp(printer['income'])}$/час.\n"
            f"🏧 Можно снять: {sp(int(stored))}$\n"
            f"🎨 Осталось картриджа: {ink:.0f}%\n"
            'Используйте «Принтер снять» или «Принтер заправить».'
        )

    @dispatcher.message(command_text.regexp(r"^кейс инфо\s+[1-4]$"))
    async def cmd_case_info(message, user):
        case_id = int(message.text.split()[2])
        odds = {
            1: "Опыт — 47.87%\nИгровая валюта — 42.55%\nРейтинг — 0.53%\n"
               "Крупная сумма — 4.26%\nНичего — 4.79%",
            2: "Опыт — 51.26%\nИгровая валюта — 19.22%\nРейтинг — 0.032%\n"
               "Крупная сумма — 1.92%\nСекретные предметы — 3.84%\n"
               "Временный VIP — 0.006%\nНичего — 23.71%",
            3: "содержимое донат-кейса доступно владельцам такого кейса.",
            4: "кейс выдаётся в конкурсах, активностях и событиях.",
        }
        count = await _get_case_count(user["id"], case_id)
        await message.reply(
            f'из «📦 {CASES[case_id]["name"]}» может выпасть:\n{odds[case_id]}\n'
            f"📦 У тебя: {count} шт."
        )

    @dispatcher.message(command_text.regexp(r"^кейсы(?:\s+\d+\s+\d+)?$"))
    async def cmd_cases(message, user):
        parts = message.text.lower().split()
        if len(parts) == 3:
            case_id, quantity = int(parts[1]), int(parts[2])
            if case_id not in CASES or case_id == 4 or quantity < 1:
                await message.reply("укажите номер платного кейса и количество. ❌")
                return
            if quantity > 1000:
                await message.reply("за один раз можно купить не более 1.000 кейсов. ❌")
                return
            case = CASES[case_id]
            total = case["price"] * quantity
            currency = case["currency"]
            column = "gb" if currency == "gb" else "balance"
            async with aiosqlite.connect(db.DB_PATH) as connection:
                await connection.execute("BEGIN IMMEDIATE")
                cursor = await connection.execute(
                    "SELECT {} FROM users WHERE id = ?".format(column),
                    (user["id"],),
                )
                available = (await cursor.fetchone())[0]
                if available < total:
                    await connection.rollback()
                    unit = "GB" if currency == "gb" else "$"
                    await message.reply(
                        f"недостаточно средств. Нужно {sp(total)}{unit}."
                    )
                    return
                await connection.execute(
                    "UPDATE users SET {} = {} - ? WHERE id = ?".format(column, column),
                    (total, user["id"]),
                )
                await connection.execute(
                    "INSERT INTO player_cases (user_id, case_id, quantity) "
                    "VALUES (?, ?, ?) ON CONFLICT(user_id, case_id) "
                    "DO UPDATE SET quantity = quantity + excluded.quantity",
                    (user["id"], case_id, quantity),
                )
                await connection.commit()
            await message.reply(
                f'вы успешно купили «📦 {case["name"]}» ({sp(quantity)} шт.) 💰'
            )
            return

        async with aiosqlite.connect(db.DB_PATH) as connection:
            cursor = await connection.execute(
                "SELECT case_id, quantity FROM player_cases WHERE user_id = ?",
                (user["id"],),
            )
            inventory = dict(await cursor.fetchall())
        lines = []
        for case_id in (1, 2, 3):
            case = CASES[case_id]
            unit = "GB" if case["currency"] == "gb" else "$"
            lines.append(
                f"{case_id}. {case['name']}: {sp(case['price'])}{unit}\n"
                f'Купить: "кейсы {case_id} [кол-во]"; информация: "кейс инфо {case_id}"'
            )
        lines.append('4. Кейс «Безлимит» — выдаётся в событиях и активностях.')
        for case_id, quantity in sorted(inventory.items()):
            lines.append(f"📦 {CASES[case_id]['name']} ({quantity} шт.)")
        lines.append('Открыть: «кейс открыть [номер] [кол-во]».')
        await message.reply("кейсы:\n" + "\n".join(lines))

    @dispatcher.message(command_text.regexp(r"^кейс(?:\s+.*)?$"))
    async def cmd_open_case(message, user):
        parts = message.text.lower().split()
        if len(parts) == 2 and parts[1] == "инфо":
            await message.reply('используйте «кейс инфо [1-4]».')
            return
        if len(parts) < 2:
            await message.reply(
                'Используйте «Кейсы» для покупки и «Кейс открыть [номер] [кол-во]».'
            )
            return
        if parts[1] == "открыть":
            if len(parts) < 3 or len(parts) > 4:
                await message.reply('использование: «кейс открыть [номер] [кол-во]».')
                return
            if not parts[2].isdigit() or (len(parts) == 4 and not parts[3].isdigit()):
                await message.reply('использование: «кейс открыть [номер] [кол-во]».')
                return
            case_id = int(parts[2])
            requested = int(parts[3]) if len(parts) == 4 else 1
        else:
            if len(parts) not in (2, 3):
                await message.reply('использование: «кейс [номер] [кол-во]».')
                return
            if not parts[1].isdigit() or (len(parts) == 3 and not parts[2].isdigit()):
                await message.reply('использование: «кейс [номер] [кол-во]».')
                return
            case_id = int(parts[1])
            requested = int(parts[2]) if len(parts) == 3 else 1
        if case_id not in CASES or requested < 1:
            await message.reply("такого кейса нет. ❌")
            return
        amount = min(requested, 10)
        async with aiosqlite.connect(db.DB_PATH) as connection:
            await connection.execute("BEGIN IMMEDIATE")
            cursor = await connection.execute(
                "SELECT quantity FROM player_cases WHERE user_id = ? AND case_id = ?",
                (user["id"], case_id),
            )
            row = await cursor.fetchone()
            owned = row[0] if row else 0
            if owned < 1:
                await connection.rollback()
                await message.reply(
                    f'у Вас нет «{CASES[case_id]["name"]}»! 🙄'
                )
                return
            amount = min(amount, owned)
            balance = 0
            experience = 0
            rating = 0
            empty = 0
            gb = 0
            for _ in range(amount):
                roll = random.random()
                if case_id == 1:
                    if roll < 0.4787:
                        experience += random.randint(1, 50)
                    elif roll < 0.9042:
                        balance += random.randint(10000000, 50000000)
                    elif roll < 0.9095:
                        rating += 1
                    elif roll < 0.9521:
                        balance += random.randint(100000000, 500000000)
                    else:
                        empty += 1
                elif case_id == 2:
                    if roll < 0.5126:
                        experience += random.randint(50, 200)
                    elif roll < 0.7048:
                        balance += random.randint(250000000, 1500000000)
                    elif roll < 0.70512:
                        rating += 1
                    elif roll < 0.72432:
                        balance += random.randint(1000000000, 5000000000)
                    elif roll < 0.76272:
                        balance += random.randint(1000000000, 3000000000)
                    else:
                        empty += 1
                elif case_id == 3:
                    if roll < 0.5:
                        gb += random.randint(100, 1000)
                    else:
                        empty += 1
                else:
                    if roll < 0.7:
                        gb += random.randint(5000, 50000)
                    else:
                        empty += 1
            await connection.execute(
                "UPDATE users SET balance = balance + ?, exp = exp + ?, "
                "rating = rating + ?, gb = gb + ? WHERE id = ?",
                (balance, experience, rating, gb, user["id"]),
            )
            await connection.execute(
                "UPDATE player_cases SET quantity = quantity - ? "
                "WHERE user_id = ? AND case_id = ?",
                (amount, user["id"], case_id),
            )
            await connection.commit()
        result = [f"открыто кейсов: {amount} 🎁"]
        if balance:
            result.append(f"💰 Валюта: +{sp(balance)}$")
        if experience:
            result.append(f"🏆 Опыт: +{sp(experience)}")
        if rating:
            result.append(f"👑 Рейтинг: +{rating}")
        if gb:
            result.append(f"💠 GB: +{sp(gb)}")
        if empty:
            result.append(f"😒 Пустых открытий: {empty}")
        result.append(f"📦 Осталось: {owned - amount} шт.")
        await message.reply("\n".join(result))
        await record_quest(user["id"], 7, amount=amount)

    @dispatcher.message(command_text.regexp(r"^(планета|планеты|планета изучить)$"))
    async def cmd_planets(message, user):
        now = time.time()
        command = message.text.lower()
        if command == "планеты":
            planet_id, completed, active, finishes_at = await _planet_state(user["id"])
            lines = []
            for index, planet in enumerate(PLANETS, 1):
                if index < planet_id:
                    status = "✅ изучена"
                elif index > planet_id:
                    status = "🔒 пока недоступна"
                elif active and finishes_at > now:
                    status = f"🔭 изучается уровень {active}/10"
                elif active:
                    status = (
                        f"✅ уровень {active}/10 завершён; отправь «планета», "
                        "чтобы обновить прогресс"
                    )
                else:
                    status = f"📍 прогресс {completed}/10"
                lines.append(
                    f"{index}. {planet['name']} — {planet['distance']}\n"
                    f"   {status}"
                )
            await message.reply(
                "🪐 Список планет:\n\n"
                + "\n\n".join(lines)
                + "\n\n«Планета» — посмотреть прогресс; "
                "«Планета изучить» — начать следующий уровень.",
                reply_markup=_planet_keyboard(),
            )
            return

        start_research = command == "планета изучить"
        async with aiosqlite.connect(db.DB_PATH) as connection:
            await connection.execute("BEGIN IMMEDIATE")
            await connection.execute(
                "INSERT OR IGNORE INTO planet_progress (user_id) VALUES (?)",
                (user["id"],),
            )
            cursor = await connection.execute(
                "SELECT planet_id, completed_level, active_level, finishes_at "
                "FROM planet_progress WHERE user_id = ?",
                (user["id"],),
            )
            planet_id, completed, active, finishes_at = await cursor.fetchone()
            if active and finishes_at <= now:
                completed = active
                active = 0
                finishes_at = 0
                if completed >= 10:
                    planet_id += 1
                    completed = 0
                await connection.execute(
                    "UPDATE planet_progress SET planet_id = ?, completed_level = ?, "
                    "active_level = 0, finishes_at = 0 WHERE user_id = ?",
                    (planet_id, completed, user["id"]),
                )
            if active or not start_research:
                await connection.commit()
                await message.reply(_planet_message(
                    planet_id, completed, active, finishes_at
                ), reply_markup=_planet_keyboard())
                return
            if planet_id > len(PLANETS):
                await connection.commit()
                await message.reply(_planet_message(
                    planet_id, completed, active, finishes_at
                ), reply_markup=_planet_keyboard())
                return
            next_level = completed + 1
            price = PLANETS[planet_id - 1]["base_cost"] * next_level
            cursor = await connection.execute(
                "UPDATE users SET balance = balance - ? WHERE id = ? AND balance >= ?",
                (price, user["id"], price),
            )
            if cursor.rowcount != 1:
                await connection.rollback()
                await message.reply(
                    f"у тебя не хватает денег, нужно {sp(price)}$ ❌"
                )
                return
            duration = 21600 * next_level
            finishes_at = now + duration
            await connection.execute(
                "UPDATE planet_progress SET active_level = ?, finishes_at = ? "
                "WHERE user_id = ?",
                (next_level, finishes_at, user["id"]),
            )
            await connection.commit()
        hours = duration // 3600
        await message.reply(
            f'изучение планеты «{PLANETS[planet_id - 1]["name"]}» началось. 🚀🔭\n'
            f"Изучается уровень: {next_level}/10\n⏳ Длительность: {hours} ч.\n"
            f"📅 Завершится: {datetime.fromtimestamp(finishes_at).strftime('%H:%M, %d.%m.%Y')}\n"
            'Позже напишите «планета», чтобы посмотреть прогресс.',
            reply_markup=_planet_keyboard(),
        )

    @dispatcher.message(command_text.regexp(r"^босс(?:\s+(сила\s+\d+|удар|атака))?$"))
    async def cmd_boss(message, user):
        parts = message.text.lower().split()
        if len(parts) >= 2 and parts[1] == "сила":
            if len(parts) != 3:
                await message.reply('используйте «босс сила [1-50]».')
                return
            amount = int(parts[2])
            power = user["boss_power"]
            if amount < 1 or amount > 50 or power + amount > 500:
                await message.reply("сила атаки должна быть в диапазоне от 1 до 500. ⚔")
                return
            cost = amount * max(2000000, power * 2000000)
            async with aiosqlite.connect(db.DB_PATH) as connection:
                await connection.execute("BEGIN IMMEDIATE")
                cursor = await connection.execute(
                    "UPDATE users SET balance = balance - ?, boss_power = boss_power + ? "
                    "WHERE id = ? AND balance >= ? AND boss_power = ?",
                    (cost, amount, user["id"], cost, power),
                )
                if cursor.rowcount != 1:
                    await connection.rollback()
                    await message.reply("недостаточно денег для улучшения силы атаки. ❌")
                    return
                await connection.commit()
            await message.reply(
                f"сила атаки улучшена. 🥊💸 Потрачено: {sp(cost)}$\n"
                f"👊 Новый удар: {power + amount} урона\n"
                "💡 Для быстрого улучшения: «Босс сила [1-50]»."
            )
            return

        if len(parts) >= 2 and parts[1] in ("удар", "атака"):
            async with aiosqlite.connect(db.DB_PATH) as connection:
                await connection.execute("BEGIN IMMEDIATE")
                cursor = await connection.execute(
                    "SELECT name, hp, max_hp FROM boss_state WHERE id = 1"
                )
                name, hp, max_hp = await cursor.fetchone()
                damage = random.randint(
                    max(1, user["boss_power"] // 2), max(1, user["boss_power"])
                )
                remaining = max(0, hp - damage)
                await connection.execute(
                    "UPDATE boss_state SET hp = ? WHERE id = 1", (remaining,)
                )
                await connection.execute(
                    "INSERT INTO boss_damage (user_id, damage, hits) VALUES (?, ?, 1) "
                    "ON CONFLICT(user_id) DO UPDATE SET damage = damage + excluded.damage, "
                    "hits = hits + 1",
                    (user["id"], damage),
                )
                cursor = await connection.execute(
                    "SELECT hits FROM boss_damage WHERE user_id = ?", (user["id"],)
                )
                hits = (await cursor.fetchone())[0]
                reward = 5000 if hits % 100 == 0 else 0
                if remaining == 0:
                    reward += 500000
                    next_name = random.choice(BOSS_NAMES)
                    next_hp = random.randint(100000, 1000000)
                    await connection.execute(
                        "UPDATE boss_state SET name = ?, hp = ?, max_hp = ? WHERE id = 1",
                        (next_name, next_hp, next_hp),
                    )
                    await connection.execute(
                        "INSERT INTO player_cases (user_id, case_id, quantity) "
                        "VALUES (?, 4, 1) ON CONFLICT(user_id, case_id) "
                        "DO UPDATE SET quantity = quantity + 1",
                        (user["id"],),
                    )
                if reward:
                    await connection.execute(
                        "UPDATE users SET gb = gb + ? WHERE id = ?",
                        (reward, user["id"]),
                    )
                await connection.commit()
            details = (
                f"ты нанёс {sp(damage)} урона боссу «{name}». 🥊\n"
                f"❤ Осталось здоровья: {sp(remaining)} / {sp(max_hp)}\n"
                f"🎯 Твой урон: {sp(damage)}\n👊 Ударов: {hits}"
            )
            if remaining == 0:
                details += "\n💥 Босс побеждён! Ты получил кейс «Безлимит»."
            if reward:
                details += f"\n💠 Награда: {sp(reward)} GB"
            await record_quest(user["id"], 13, amount=damage)
            await record_quest(user["id"], 14, amount=damage)
            await message.reply(details)
            return

        async with aiosqlite.connect(db.DB_PATH) as connection:
            cursor = await connection.execute(
                "SELECT name, hp, max_hp FROM boss_state WHERE id = 1"
            )
            name, hp, max_hp = await cursor.fetchone()
            cursor = await connection.execute(
                "SELECT damage, hits FROM boss_damage WHERE user_id = ?",
                (user["id"],),
            )
            stats = await cursor.fetchone()
        damage, hits = stats if stats else (0, 0)
        await message.reply(
            f"босс: {name} 🦍\n❤ Здоровье: {sp(hp)} / {sp(max_hp)} HP\n"
            f"🎯 Твой урон: {sp(damage)}\n👊 Ударов: {hits}\n"
            f"🥊 Сила: {user['boss_power']}\n"
            'Команды: «Босс удар» и «Босс сила [1-50]».'
        )

    @dispatcher.message(command_text == "квесты")
    async def cmd_quests(message, user):
        await record_quest(
            user["id"], 9, amount=user["totem_level"], absolute=True
        )
        await record_quest(user["id"], 10, amount=user["opit"], absolute=True)
        async with aiosqlite.connect(db.DB_PATH) as connection:
            cursor = await connection.execute(
                "SELECT damage FROM boss_damage WHERE user_id = ?", (user["id"],)
            )
            damage_row = await cursor.fetchone()
        if damage_row:
            await record_quest(
                user["id"], 13, amount=damage_row[0], absolute=True
            )
            await record_quest(
                user["id"], 14, amount=damage_row[0], absolute=True
            )
        async with aiosqlite.connect(db.DB_PATH) as connection:
            cursor = await connection.execute(
                "SELECT quest_id, progress, completed FROM player_quests "
                "WHERE user_id = ?",
                (user["id"],),
            )
            states = {row[0]: row[1:] for row in await cursor.fetchall()}
        lines = []
        for quest_id, (title, target, reward, _, currency) in enumerate(QUESTS, 1):
            progress, completed = states.get(quest_id, (0, 0))
            mark = "✅" if completed else "❌"
            reward_text = f"{sp(reward)} {'GB' if currency == 'gb' else '$'}"
            lines.append(
                f"{mark} №{quest_id}. {title} ({reward_text}) "
                f"[{progress}/{target}]"
            )
        await message.reply("доступные квесты:\n" + "\n".join(lines))

    @dispatcher.message(command_text.regexp(r"^тотем(?:\s+улучшить)?$"))
    async def cmd_totem(message, user):
        if message.text.lower().endswith("улучшить"):
            async with aiosqlite.connect(db.DB_PATH) as connection:
                await connection.execute("BEGIN IMMEDIATE")
                cursor = await connection.execute(
                    "SELECT totem_level FROM users WHERE id = ?",
                    (user["id"],),
                )
                level = (await cursor.fetchone())[0]
                if level >= 50:
                    await connection.rollback()
                    await message.reply("тотем уже достиг максимального 50 уровня. ✅")
                    return
                cost = level * 100000000
                cursor = await connection.execute(
                    "UPDATE users SET balance = balance - ?, totem_level = ? "
                    "WHERE id = ? AND balance >= ? AND totem_level = ?",
                    (cost, level + 1, user["id"], cost, level),
                )
                if cursor.rowcount != 1:
                    await connection.rollback()
                    await message.reply(
                        f"недостаточно денег. Для улучшения нужно {sp(cost)}$. 😒"
                    )
                    return
                await connection.commit()
            await record_quest(user["id"], 9, amount=level + 1, absolute=True)
            await message.reply(
                f"тотем улучшен до {level + 1} уровня. 🗿\n"
                f"💸 Потрачено: {sp(cost)}$"
            )
            return

        level = user["totem_level"]
        await record_quest(user["id"], 9, amount=level, absolute=True)
        if level >= 50:
            await message.reply("🗿 Тотем: 50/50 уровень — максимальный.")
        else:
            cost = level * 100000000
            await message.reply(
                f"🗿 Уровень тотема: {level}/50\n"
                f"⬆ Следующий уровень: {level + 1}\n"
                f"💸 Стоимость улучшения: {sp(cost)}$\n"
                'Для улучшения отправь «Тотем улучшить».'
            )

    @dispatcher.message(command_text.regexp(r"^(гонка|гонки)$"))
    async def cmd_race(message, user):
        player_wins = random.choice((True, False))
        if player_wins:
            await record_quest(user["id"], 11)
            await message.reply("🏁 Ты обогнал соперника и выиграл гонку! 🏆")
        else:
            await record_quest(user["id"], 11, success=False)
            await message.reply("🏁 Соперник оказался быстрее. Серия побед сброшена. 😕")

    @dispatcher.message(command_text == "аукцион")
    async def cmd_auction(message, user):
        settings = await db.get_settings()
        if not settings.get("auction_enabled", False):
            await cancel_active_auction()
            await message.reply("аукцион отключён владельцем бота. 🔒")
            return
        finished = await _settle_expired_auction()
        if finished:
            if finished["winner_id"] is None:
                await message.reply(
                    f"⏱ Аукцион одежды «{finished['item_name']}» завершён без ставок."
                )
            else:
                winner = await db.get_user(finished["winner_id"])
                winner_name = (
                    html_escape(str(winner["tag"]))
                    if winner
                    else str(finished["winner_id"])
                )
                await message.reply(
                    f"🏆 Аукцион завершён!\n"
                    f"👕 Одежда: {finished['item_name']}\n"
                    f"🥇 Победитель: {winner_name}\n"
                    f"💰 Ставка: {sp(finished['highest_bid'])}$"
                )
            return

        async with aiosqlite.connect(db.DB_PATH) as connection:
            cursor = await connection.execute(
                "SELECT item_name, highest_bid, highest_bidder_id, ends_at, status "
                "FROM clothing_auctions WHERE id = 1"
            )
            auction = await cursor.fetchone()
            if not auction or auction[4] != "active":
                item_name = random.choice(
                    ("Кожаная куртка", "Золотая цепь", "Неоновая маска", "Шляпа босса")
                )
                ends_at = time.time() + 120
                await connection.execute(
                    "INSERT INTO clothing_auctions "
                    "(id, item_name, highest_bid, highest_bidder_id, ends_at, status) "
                    "VALUES (1, ?, 0, NULL, ?, 'active') "
                    "ON CONFLICT(id) DO UPDATE SET item_name = excluded.item_name, "
                    "highest_bid = 0, highest_bidder_id = NULL, "
                    "ends_at = excluded.ends_at, status = 'active'",
                    (item_name, ends_at),
                )
                await connection.commit()
                auction = (item_name, 0, None, ends_at, "active")
            else:
                item_name, highest_bid, bidder_id, ends_at, _ = auction

        item_name, highest_bid, bidder_id, ends_at, _ = auction
        remaining = max(0, int(ends_at - time.time()))
        leader_text = (
            f"Текущая ставка: {sp(highest_bid)}$"
            f"{' (ваша ставка)' if bidder_id == user['id'] else ''}"
            if bidder_id is not None
            else "Стартовая ставка: 100.000$"
        )
        await message.reply(
            f"🔨 Аукцион одежды\n👕 Лот: {item_name}\n{leader_text}\n"
            f"⏳ До конца: {remaining} сек.\n"
            'Сделать ставку: «Аукцион ставка [сумма]».\n'
            'После окончания напиши «Аукцион», чтобы получить результат.'
        )

    @dispatcher.message(command_text.regexp(r"^аукцион\s+ставка\s+(\d+)$"))
    async def cmd_auction_bid(message, user):
        settings = await db.get_settings()
        if not settings.get("auction_enabled", False):
            await cancel_active_auction()
            await message.reply("аукцион отключён владельцем бота. 🔒")
            return
        bid = int(message.text.split()[-1])
        now = time.time()
        async with aiosqlite.connect(db.DB_PATH) as connection:
            await connection.execute("BEGIN IMMEDIATE")
            cursor = await connection.execute(
                "SELECT item_name, highest_bid, highest_bidder_id, ends_at, status "
                "FROM clothing_auctions WHERE id = 1"
            )
            auction = await cursor.fetchone()
            if not auction or auction[4] != "active":
                await connection.rollback()
                await message.reply("активного аукциона нет. Отправь «Аукцион».")
                return
            item_name, highest_bid, bidder_id, ends_at, _ = auction
            if ends_at <= now:
                await connection.rollback()
                finished = await _settle_expired_auction(now)
                if finished and finished["winner_id"] is not None:
                    winner = await db.get_user(finished["winner_id"])
                    winner_name = (
                        html_escape(str(winner["tag"]))
                        if winner
                        else str(finished["winner_id"])
                    )
                    await message.reply(
                        f"⏱ Торги завершены.\n👕 Лот: {finished['item_name']}\n"
                        f"🥇 Победитель: {winner_name}\n"
                        f"💰 Ставка: {sp(finished['highest_bid'])}$"
                    )
                else:
                    await message.reply("⏱ Время торгов закончилось, победителя нет.")
                return
            minimum_bid = max(100000, highest_bid + 1)
            if bid < minimum_bid:
                await connection.rollback()
                await message.reply(
                    f"ставка должна быть не меньше {sp(minimum_bid)}$. 😒"
                )
                return
            charge = bid - highest_bid if bidder_id == user["id"] else bid
            cursor = await connection.execute(
                "UPDATE users SET balance = balance - ? "
                "WHERE id = ? AND balance >= ?",
                (charge, user["id"], charge),
            )
            if cursor.rowcount != 1:
                await connection.rollback()
                await message.reply("недостаточно денег для этой ставки. 😒")
                return
            if bidder_id is not None and bidder_id != user["id"]:
                await connection.execute(
                    "UPDATE users SET balance = balance + ? WHERE id = ?",
                    (highest_bid, bidder_id),
                )
            await connection.execute(
                "UPDATE clothing_auctions SET highest_bid = ?, highest_bidder_id = ? "
                "WHERE id = 1 AND status = 'active'",
                (bid, user["id"]),
            )
            await connection.commit()
        await message.reply(
            f"✅ Твоя ставка {sp(bid)}$ принята за лот «{item_name}»."
        )

    @dispatcher.message(command_text == "гардероб")
    async def cmd_wardrobe(message, user):
        async with aiosqlite.connect(db.DB_PATH) as connection:
            cursor = await connection.execute(
                "SELECT item_name FROM player_clothes "
                "WHERE user_id = ? ORDER BY acquired_at DESC, id DESC",
                (user["id"],),
            )
            clothes = [row[0] for row in await cursor.fetchall()]
        if not clothes:
            await message.reply("в гардеробе пока нет одежды. Выиграй лот командой «Аукцион».")
            return
        await message.reply(
            "👕 Твой гардероб:\n" + "\n".join(f"• {item}" for item in clothes)
        )

    @dispatcher.message(command_text == "капча")
    async def cmd_captcha(message, user):
        first = random.randint(10, 50)
        second = random.randint(10, 50)
        question = f"{first} + {second}"
        expires_at = time.time() + 300
        async with aiosqlite.connect(db.DB_PATH) as connection:
            await connection.execute(
                "INSERT INTO captcha_challenges (user_id, question, answer, expires_at) "
                "VALUES (?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET "
                "question = excluded.question, answer = excluded.answer, "
                "expires_at = excluded.expires_at",
                (user["id"], question, first + second, expires_at),
            )
            await connection.commit()
        await message.reply(
            f"🤖 Капча: сколько будет {question}?\n"
            "Отправь ответ командой «Капча [число]». Время — 5 минут."
        )

    @dispatcher.message(command_text.regexp(r"^капча\s+(\d+)$"))
    async def cmd_captcha_answer(message, user):
        answer = int(message.text.split()[-1])
        async with aiosqlite.connect(db.DB_PATH) as connection:
            cursor = await connection.execute(
                "SELECT answer, expires_at FROM captcha_challenges WHERE user_id = ?",
                (user["id"],),
            )
            challenge = await cursor.fetchone()
            if not challenge:
                await message.reply("сначала начни проверку командой «Капча».")
                return
            expected, expires_at = challenge
            if expires_at <= time.time():
                await connection.execute(
                    "DELETE FROM captcha_challenges WHERE user_id = ?",
                    (user["id"],),
                )
                await connection.commit()
                await message.reply("время капчи истекло. Начни заново командой «Капча».")
                return
            if answer != expected:
                await message.reply("неверный ответ, попробуй ещё раз. 😕")
                return
            await connection.execute(
                "DELETE FROM captcha_challenges WHERE user_id = ?",
                (user["id"],),
            )
            await connection.commit()
        await record_quest(user["id"], 15)
        await message.reply("✅ Капча пройдена!")

    @dispatcher.message(command_text == "материя")
    async def cmd_matter(message, user):
        await message.reply(f"у вас {sp(user['matter'])} материи. 🌌")

    @dispatcher.message(command_text == "госномер")
    async def cmd_plate(message, user):
        plate = user["plate"]
        if not plate:
            letters = "АВЕКМНОРСТУХ"
            plate = (
                random.choice(letters)
                + "".join(str(random.randint(0, 9)) for _ in range(3))
                + "".join(random.choice(letters) for _ in range(2))
                + " " + str(random.randint(1, 99))
            )
            await db.update_user(user["id"], plate=plate)
        await message.reply(f"твой госномер: {plate}")
