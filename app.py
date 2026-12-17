import asyncio
import aiohttp
import sys
import time
from difflib import get_close_matches
from html import escape as html_escape
import random
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    Update,
)
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramNetworkError,
    TelegramUnauthorizedError,
)

from config import BOT_TOKEN, OWNER_ID
from utils import (
    sp, rn, gi, decl, rnd, pick, ROTATE_TEXT, normalize_command_text,
)
from data import (CARS, YACHTS, AIRPLANES, HELICOPTERS, HOMES, APARTMENTS,
                  PHONES, PETS, PETSUPD, FARMS, BUSINESSES, LEGACY_BUSINESS_9, WORKS)
from advanced_systems import (
    cancel_active_auction,
    get_newbie_path_text,
    record_farm_sale,
    record_newbie_step,
    record_quest,
    register_system_handlers,
)
from double_game import DoubleGame, register_double_handlers
import database as db

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
)
dp = Dispatcher()
double = DoubleGame(bot=bot, db=db)
register_double_handlers(dp, double)

BTC = 6000
PROMO = {"enabled": False, "used": 0, "limit": 100, "type": "balance", "value": 1000000}


def get_ordinary_business(business_id):
    if business_id == LEGACY_BUSINESS_9["id"]:
        return LEGACY_BUSINESS_9
    return BUSINESSES[business_id - 1]


COMMAND_SUGGESTIONS = {
    "помощь": "Помощь",
    "меню": "Меню",
    "анекдот": "Анекдот",
    "переверни": "Переверни [фраза]",
    "шар": "Шар [фраза]",
    "инфа": "Инфа [фраза]",
    "шанс": "Шанс [фраза]",
    "вероятность": "Вероятность [фраза]",
    "выбери": "Выбери [вариант] или [вариант]",
    "донат": "Донат",
    "профиль": "Профиль",
    "проф": "Профиль",
    "баланс": "Баланс",
    "банк": "Банк [сумма]",
    "передать": "Передать [ID] [сумма]",
    "рейтинг": "Рейтинг [количество]",
    "ник": "Ник [имя]",
    "магазин": "Магазин",
    "продать": "Продать [предмет]",
    "машина": "Машины [номер]",
    "яхта": "Яхты [номер]",
    "самолет": "Самолёт [номер]",
    "вертолет": "Вертолёт [номер]",
    "дом": "Дома [номер]",
    "квартира": "Квартира [номер]",
    "телефон": "Телефон [номер]",
    "питомцы": "Питомцы [номер]",
    "питомец": "Питомец",
    "фермы": "Фермы [номер] [количество]",
    "ферма": "Ферма",
    "босс": "Босс [удар/сила 1-50]",
    "кейс": "Кейс открыть [номер] [количество]",
    "кейсы": "Кейсы [номер] [количество]",
    "принтер": "Принтер [снять/заправить]",
    "принтеры": "Принтеры [номер]",
    "планета": "Планета [изучить]",
    "планеты": "Планеты",
    "квесты": "Квесты",
    "материя": "Материя",
    "госномер": "Госномер",
    "игры": "Игры",
    "путь": "Путь новичка",
    "бизнес": "Бизнес",
    "бизнесы": "Бизнесы [номер]",
    "работа": "Работа",
    "работать": "Работать",
    "уволиться": "Уволиться",
    "кубик": "Кубик [1-6]",
    "куб": "Куб [1-6]",
    "казино": "Казино [сумма]",
    "гонка": "Гонка",
    "гонки": "Гонки",
    "аукцион": "Аукцион ставка [сумма]",
    "гардероб": "Гардероб",
    "капча": "Капча [число]",
    "тотем": "Тотем [улучшить]",
    "краш": "Краш [коэффициент] [ставка]",
    "трейд": "Трейд [вверх/вниз] [сумма]",
    "стаканчик": "Стаканчик [1-3] [сумма]",
    "сейф": "Сейф [две цифры]",
    "курс": "Курс",
    "биткоин": "Биткоин [количество]",
    "топ": "Топ",
    "топ деньги": "Топ деньги",
    "бонус": "Бонус",
    "брак": "Брак [ID]",
    "браки": "Браки",
    "развод": "Развод",
    "дата": "Дата [ID]",
    "репорт": "Репорт [текст]",
    "реп": "Реп [текст]",
    "правила": "Правила",
    "rules": "Правила",
    "реши": "Реши [пример]",
    "копать": "Копать [железо/золото/алмазы]",
    "железо": "Железо",
    "золото": "Золото",
    "алмазы": "Алмазы",
    "опыт": "Опыт",
    "таксовать": "Таксовать",
    "взломать": "Взломать",
    "взлом": "Взлом",
    "поход": "Поход",
    "промо": "Промо [код]",
    "выдать": "Выдать [ID] [сумма]",
    "бан": "Бан [ID]",
    "разбан": "Разбан [ID]",
    "ответ": "Ответ [ID] [текст]",
    "рассылка": "Рассылка [текст]",
    "админ": "Админ [ID] [уровень 0-4]",
    "админка": "Админка",
    "игрок": "Игрок [ID]",
    "игроки": "Игроки",
    "банлист": "Банлист",
    "снять": "Снять [ID] [сумма]",
    "передачи": "Передачи [ID] [вкл/выкл]",
}
COMMAND_USAGE = {
    command.replace("ё", "е"): title
    for command, title in COMMAND_SUGGESTIONS.items()
    if "[" in title
}

# ---------- helpers ----------
def parse_money(s, balance=0):
    if not s:
        return None
    s = str(s).lower().replace(".", "").replace(",", "")
    s = s.replace("к", "000").replace("k", "000")
    s = s.replace("м", "000000").replace("m", "000000")
    if s in ("вабанк", "вобанк", "все", "всё"):
        return balance
    try:
        v = int(float(s))
    except Exception:
        return None
    return v if v > 0 else None

async def get_or_create(msg: Message):
    user = await db.get_user(msg.from_user.id)
    if not user:
        date = datetime.now()
        reg = f"{date.day}.{date.month}.{date.year}"
        referral_uid = None
        parts = (msg.text or "").split(maxsplit=1)
        if len(parts) == 2:
            parameter = parts[1].strip()
            if parameter.startswith("ref_"):
                parameter = parameter[4:]
            if parameter.isdigit():
                referrer = await db.get_user_by_uid(int(parameter))
                if referrer and referrer["id"] != msg.from_user.id:
                    referral_uid = referrer["uid"]
        user = await db.create_user(
            msg.from_user.id,
            msg.from_user.first_name or "Игрок",
            reg,
            referal=referral_uid,
        )
    return user

def _mention_name(user):
    tag = (user.get("tag") or "").strip() or user.get("username") or "Игрок"
    tag = html_escape(tag)
    username = user.get("username")
    if username:
        return f'<a href="https://t.me/{html_escape(username)}">{tag}</a>'
    return tag


def _with_user_mention(user, text):
    """Добавить упоминание игрока перед текстом, если у него включён «Ник вкл»."""
    if not user or not user.get("mention"):
        return text
    mention_html = _mention_name(user)
    if text.startswith(mention_html):
        return text
    return f"{mention_html}, {text}"


async def reply(msg: Message, text: str, keyboard=None, user=None):
    if keyboard is None:
        keyboard = menu_shortcut_keyboard()
    if user is None:
        from_user_id = getattr(getattr(msg, "from_user", None), "id", None)
        if from_user_id is not None:
            user = await db.get_user(from_user_id)
    if user is not None:
        text = _with_user_mention(user, text)
    return await msg.reply(text, reply_markup=keyboard)

def admin_help_text(level):
    lines = [
        "👤 Игрок [ID] — карточка игрока и его состояние.",
        "👥 Игроки — последние зарегистрированные игроки.",
        "🚫 Банлист — список заблокированных игроков.",
        "✉ Ответ [ID] [текст] — отправить игроку сообщение.",
    ]
    if level >= 2:
        lines.extend([
            "💰 Выдать [ID] [сумма] — начислить деньги.",
            "➖ Снять [ID] [сумма] — списать деньги с баланса.",
            "⛔ Бан [ID] — заблокировать игрока.",
            "✅ Разбан [ID] — снять блокировку.",
        ])
    if level >= 4:
        lines.extend([
            "🔒 Админ — выдать себе максимальные права; Админ [ID] [уровень 0-4] — изменить права (только владелец).",
            "🔁 Передачи [ID] [вкл/выкл] — разрешить или запретить переводы.",
            "📢 Рассылка [текст] — отправить сообщение всем игрокам.",
            "🎟 Промо [сумма], Промо лимит [число], Промо тип [баланс/btc], Промо вкл.",
            "🔄 Рестарт — перезапустить бота.",
        ])
    lines.append("🛠 Админка — статистика и доступные команды.")
    return "🛡 Команды администратора:\n" + "\n".join(lines)

async def notify_user(user, text):
    try:
        await bot.send_message(user["id"], text)
    except (TelegramBadRequest, TelegramForbiddenError):
        return False
    return True

COMMAND_TEXT = F.text.func(normalize_command_text)

def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🔑 Бонус"),
                KeyboardButton(text="📚 Помощь"),
                KeyboardButton(text="🔋 Ферма"),
                KeyboardButton(text="🧭 Меню"),
            ],
            [KeyboardButton(text="🛤 Путь новичка")],
        ],
        resize_keyboard=True
    )

MENU_ACTIONS = {
    "help": ("📚 Помощь", "помощь", None, 0, False),
    "joke": ("🙊 Анекдот", "анекдот", None, 0, False),
    "reverse": ("↪ Переверни [фраза]", None, "Переверни [фраза]", 0, False),
    "ball": ("🔮 Шар [фраза]", None, "Шар [фраза]", 0, False),
    "chance": ("📊 Инфа [фраза]", None, "Инфа [фраза]", 0, False),
    "chance_alias": ("🔮 Шанс [фраза]", None, "Шанс [фраза]", 0, False),
    "probability": ("⚖ Вероятность [фраза]", None, "Вероятность [фраза]", 0, False),
    "choose": ("⚖ Выбери [вариант] или [вариант]", None, "Выбери [вариант] или [вариант]", 0, False),
    "games": ("🎮 Игры", "игры", None, 0, False),
    "dice": ("🎲 Кубик [1-6]", None, "Кубик [1-6]", 0, False),
    "casino": ("🎰 Казино [сумма]", None, "Казино [сумма]", 0, False),
    "race": ("🏁 Гонка", "гонка", None, 0, False),
    "crash": ("📈 Краш", "краш", None, 0, False),
    "crash_bet": ("📈 Краш [коэффициент] [ставка]", None, "Краш [коэффициент] [ставка]", 0, False),
    "trade": ("📉 Трейд [направление] [сумма]", None, "Трейд [вверх/вниз] [сумма]", 0, False),
    "cups": ("🥛 Стаканчик [1-3] [сумма]", None, "Стаканчик [1-3] [сумма]", 0, False),
    "safe": ("🔦 Сейф [две цифры]", None, "Сейф [две цифры]", 0, False),
    "dig": ("⛏ Копать", "копать", None, 0, False),
    "dig_iron": ("⛏ Копать железо", "копать железо", None, 0, False),
    "dig_gold": ("⛏ Копать золото", "копать золото", None, 0, False),
    "dig_diamonds": ("⛏ Копать алмазы", "копать алмазы", None, 0, False),
    "taxi": ("🚕 Таксовать", "таксовать", None, 0, False),
    "hack": ("💻 Взломать", "взломать", None, 0, False),
    "hike": ("🏕 Поход", "поход", None, 0, False),
    "rate": ("📊 Курс", "курс", None, 0, False),
    "profile": ("📒 Профиль", "профиль", None, 0, False),
    "balance": ("💲 Баланс", "баланс", None, 0, False),
    "bank": ("🏦 Банк", "банк", None, 0, False),
    "bank_deposit": ("💰 Банк [сумма]", None, "Банк [сумма]", 0, False),
    "bank_withdraw": ("💸 Банк снять [сумма]", None, "Банк снять [сумма]", 0, False),
    "transfer": ("🤝 Передать [ID] [сумма]", None, "Передать [ID] [сумма]", 0, False),
    "rating": ("👑 Рейтинг", "рейтинг", None, 0, False),
    "rating_buy": ("👑 Рейтинг [количество]", None, "Рейтинг [количество]", 0, False),
    "nickname": ("✒ Ник [имя]", None, "Ник [имя]", 0, False),
    "mention_on": ("🔗 Ник вкл", "ник вкл", None, 0, False),
    "mention_off": ("🔗 Ник выкл", "ник выкл", None, 0, False),
    "notifications_on": ("🔔 Уведомления вкл", "уведомления вкл", None, 0, False),
    "notifications_off": ("🔕 Уведомления выкл", "уведомления выкл", None, 0, False),
    "shop": ("🛒 Магазин", "магазин", None, 0, False),
    "sell": ("➖ Продать [предмет]", None, "Продать [предмет]", 0, False),
    "bitcoin": ("💽 Биткоин [количество]", None, "Биткоин [количество]", 0, False),
    "top": ("🏆 Топ", "топ", None, 0, False),
    "top_money": ("💰 Топ деньги", "топ деньги", None, 0, False),
    "bonus": ("💎 Бонус", "бонус", None, 0, False),
    "donate": ("🎁 Донат", "донат", None, 0, False),
    "promo": ("🎟 Промо [код]", None, "Промо [код]", 0, False),
    "date": ("⌚ Дата [ID]", None, "Дата [ID]", 0, False),
    "report": ("🆘 Репорт [текст]", None, "Репорт [текст]", 0, False),
    "referrals": ("🔗 Рефералы", "реф", None, 0, False),
    "jobs": ("👔 Работа", "работа", None, 0, False),
    "job_apply": ("📝 Работа [номер]", None, "Работа [номер]", 0, False),
    "work": ("💼 Работать", "работать", None, 0, False),
    "fire": ("❌ Уволиться", "уволиться", None, 0, False),
    "businesses": ("🏢 Бизнесы", "бизнесы", None, 0, False),
    "business_buy": ("🏢 Бизнесы [номер]", None, "Бизнесы [номер]", 0, False),
    "business": ("💼 Бизнес", "бизнес", None, 0, False),
    "business_upgrade": ("⬆ Бизнес улучшить", "бизнес улучшить", None, 0, False),
    "business_withdraw": ("💵 Бизнес снять", "бизнес снять", None, 0, False),
    "cars": ("🚗 Машины", "машины", None, 0, False),
    "yachts": ("🛥 Яхты", "яхты", None, 0, False),
    "airplanes": ("🛩 Самолёты", "самолеты", None, 0, False),
    "helicopters": ("🚁 Вертолёты", "вертолеты", None, 0, False),
    "homes": ("🏠 Дома", "дома", None, 0, False),
    "apartments": ("🌇 Квартиры", "квартиры", None, 0, False),
    "phones": ("📱 Телефоны", "телефоны", None, 0, False),
    "pets": ("🐾 Питомцы", "питомцы", None, 0, False),
    "pet_buy": ("🐾 Питомцы [номер]", None, "Питомцы [номер]", 0, False),
    "pet": ("🐒 Питомец", "питомец", None, 0, False),
    "pet_upgrade": ("🌟 Питомец улучшить", "питомец улучшить", None, 0, False),
    "pet_hike": ("🐪 Питомец поход", "питомец поход", None, 0, False),
    "farms": ("🎒 Фермы", "фермы", None, 0, False),
    "farm_buy": ("🎒 Фермы [номер] [количество]", None, "Фермы [номер] [количество]", 0, False),
    "farm": ("🔋 Ферма", "ферма", None, 0, False),
    "printers": ("🖨 Принтеры", "принтеры", None, 0, False),
    "printer_select": ("🖨 Принтеры [номер]", None, "Принтеры [номер]", 0, False),
    "printer": ("🖨 Принтер", "принтер", None, 0, False),
    "printer_collect": ("💸 Принтер снять", "принтер снять", None, 0, False),
    "printer_refill": ("🎨 Принтер заправить", "принтер заправить", None, 0, False),
    "cases": ("📦 Кейсы", "кейсы", None, 0, False),
    "auction": ("🔨 Аукцион", "аукцион", None, 0, False),
    "wardrobe": ("👕 Гардероб", "гардероб", None, 0, False),
    "case_open": ("📦 Кейс открыть [номер] [количество]", None, "Кейс открыть [номер] [количество]", 0, False),
    "case_info": ("ℹ Кейс инфо [номер]", None, "Кейс инфо [номер]", 0, False),
    "planets": ("🪐 Планеты", "планеты", None, 0, False),
    "planet_status": ("🔭 Планета — статус", "планета", None, 0, False),
    "planet_start": ("🚀 Планета изучить", "планета изучить", None, 0, False),
    "boss": ("🦍 Босс", "босс", None, 0, False),
    "boss_attack": ("🥊 Босс удар", "босс удар", None, 0, False),
    "boss_strength": ("💪 Босс сила [1-50]", None, "Босс сила [1-50]", 0, False),
    "totem": ("🗿 Тотем", "тотем", None, 0, False),
    "totem_upgrade": ("⬆ Тотем улучшить", "тотем улучшить", None, 0, False),
    "captcha": ("🤖 Капча", "капча", None, 0, False),
    "quests": ("📜 Квесты", "квесты", None, 0, False),
    "matter": ("🌌 Материя", "материя", None, 0, False),
    "plate": ("🔢 Госномер", "госномер", None, 0, False),
    "path": ("🛤 Путь новичка", "путь", None, 0, False),
    "experience": ("🏆 Опыт", "опыт", None, 0, False),
    "iron": ("🔩 Железо", "железо", None, 0, False),
    "gold": ("🥇 Золото", "золото", None, 0, False),
    "diamonds": ("💎 Алмазы", "алмазы", None, 0, False),
    "marry": ("💍 Брак [ID]", None, "Брак [ID]", 0, False),
    "marriages": ("👪 Браки", "браки", None, 0, False),
    "divorce": ("💔 Развод", "развод", None, 0, False),
    "admin_panel": ("🛡 Админка", "админка", None, 1, False),
    "admin_player": ("👤 Игрок [ID]", None, "Игрок [ID]", 1, False),
    "admin_players": ("👥 Игроки", "игроки", None, 1, False),
    "banlist": ("⛔ Банлист", "банлист", None, 1, False),
    "give": ("💸 Выдать [ID] [сумма]", None, "Выдать [ID] [сумма]", 2, False),
    "deduct": ("➖ Снять [ID] [сумма]", None, "Снять [ID] [сумма]", 2, False),
    "ban": ("⛔ Бан [ID]", None, "Бан [ID]", 2, False),
    "unban": ("✅ Разбан [ID]", None, "Разбан [ID]", 2, False),
    "answer": ("✉ Ответ [ID] [текст]", None, "Ответ [ID] [текст]", 1, False),
    "admin_help": ("📖 Помощь админ", "помощь админ", None, 1, False),
    "admin_self": ("🔑 Выдать себе права", "админ", None, 0, True),
    "admin_set": ("🛡 Админ [ID] [уровень]", None, "Админ [ID] [уровень 0-4]", 4, True),
    "transfers": ("🔁 Передачи [ID] [вкл/выкл]", None, "Передачи [ID] [вкл/выкл]", 4, True),
    "broadcast": ("📢 Рассылка [текст]", None, "Рассылка [текст]", 4, True),
    "restart": ("🔄 Рестарт", "рестарт", None, 4, True),
    "promo_value": ("🎟 Промо [сумма]", None, "Промо [сумма]", 4, True),
    "promo_limit": ("🎟 Промо лимит [число]", None, "Промо лимит [число]", 4, True),
    "promo_type": ("🎟 Промо тип [баланс/btc]", None, "Промо тип [баланс/btc]", 4, True),
    "promo_enable": ("🎟 Промо вкл", "промо вкл", None, 4, True),
}

MENU_SECTIONS = {
    "fun": ("🍀 Развлечения", ["help", "joke", "reverse", "ball", "chance", "chance_alias", "probability", "choose"]),
    "games": ("🎮 Игры", ["games", "dice", "casino", "race", "crash", "crash_bet", "trade", "cups", "safe", "dig", "dig_iron", "dig_gold", "dig_diamonds", "taxi", "hack", "hike", "rate"]),
    "economy": ("💰 Баланс и экономика", ["profile", "balance", "bank", "bank_deposit", "bank_withdraw", "transfer", "rating", "rating_buy", "nickname", "mention_on", "mention_off", "notifications_on", "notifications_off", "shop", "sell", "bitcoin", "top", "top_money", "bonus", "donate", "promo", "date", "report", "referrals"]),
    "work": ("💼 Работа и бизнес", ["jobs", "job_apply", "work", "fire", "businesses", "business_buy", "business", "business_upgrade", "business_withdraw"]),
    "property": ("🚗 Имущество", ["cars", "yachts", "airplanes", "helicopters", "homes", "apartments", "phones", "pets", "pet_buy", "pet", "pet_upgrade", "pet_hike", "farms", "farm_buy", "farm", "printers", "printer_select", "printer", "printer_collect", "printer_refill", "cases", "case_open", "case_info", "auction", "wardrobe"]),
    "progress": ("🌌 Развитие", ["planets", "planet_status", "planet_start", "boss", "boss_attack", "boss_strength", "totem", "totem_upgrade", "captcha", "quests", "matter", "plate", "path", "experience", "iron", "gold", "diamonds"]),
    "social": ("👥 Общение", ["marry", "marriages", "divorce", "report", "referrals"]),
    "admin": ("🛡 Админка", ["admin_panel", "admin_help", "admin_player", "admin_players", "banlist", "give", "deduct", "ban", "unban", "answer", "admin_self", "admin_set", "transfers", "broadcast", "restart", "promo_value", "promo_limit", "promo_type", "promo_enable"]),
}

def _menu_action_allowed(action, user):
    _, _, _, level, owner_only = action
    return (user["settings_adm"] >= level or user["id"] == OWNER_ID) and (
        not owner_only or user["id"] == OWNER_ID
    )

def _menu_sections_keyboard(user):
    rows = []
    buttons = []
    for section_id, (title, action_ids) in MENU_SECTIONS.items():
        if section_id == "admin" and user["settings_adm"] < 1 and user["id"] != OWNER_ID:
            continue
        buttons.append(
            InlineKeyboardButton(
                text=title,
                callback_data=f"menu:section:{section_id}",
            )
        )
        if len(buttons) == 2:
            rows.append(buttons)
            buttons = []
    if buttons:
        rows.append(buttons)
    return InlineKeyboardMarkup(inline_keyboard=rows)

def _menu_section_keyboard(section_id, user):
    rows = []
    buttons = []
    for action_id in MENU_SECTIONS[section_id][1]:
        action = MENU_ACTIONS[action_id]
        if not _menu_action_allowed(action, user):
            continue
        buttons.append(
            InlineKeyboardButton(
                text=action[0],
                callback_data=f"menu:run:{action_id}",
            )
        )
        if len(buttons) == 2:
            rows.append(buttons)
            buttons = []
    if buttons:
        rows.append(buttons)
    rows.append([
        InlineKeyboardButton(text="⬅ Разделы", callback_data="menu:home")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def menu_shortcut_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="🧭 Открыть меню",
                callback_data="menu:home",
            )
        ]]
    )

async def cmd_menu(msg: Message, user):
    await msg.reply(
        "🧭 Выбери раздел:",
        reply_markup=_menu_sections_keyboard(user),
    )

@dp.message(COMMAND_TEXT.in_({"меню", "🧭 меню"}))
async def cmd_inline_menu(msg: Message, user):
    await cmd_menu(msg, user)

@dp.callback_query(F.data.startswith("menu:"))
async def handle_inline_menu(callback: CallbackQuery):
    if not isinstance(callback.message, Message):
        return await callback.answer("Это меню больше недоступно.", show_alert=True)
    user = await db.get_user(callback.from_user.id)
    if not user:
        return await callback.answer("Сначала отправь /start.", show_alert=True)

    data = callback.data.split(":")
    if callback.data == "menu:home":
        await callback.answer()
        return await callback.message.answer(
            "🧭 Выбери раздел:",
            reply_markup=_menu_sections_keyboard(user),
        )

    if len(data) == 3 and data[1] == "section":
        section_id = data[2]
        if section_id not in MENU_SECTIONS:
            return await callback.answer("Раздел не найден.", show_alert=True)
        if section_id == "admin" and user["settings_adm"] < 1 and user["id"] != OWNER_ID:
            return await callback.answer("Раздел доступен администраторам.", show_alert=True)
        await callback.answer()
        title = MENU_SECTIONS[section_id][0]
        return await callback.message.answer(
            f"{title}\nВыбери команду:",
            reply_markup=_menu_section_keyboard(section_id, user),
        )

    if len(data) == 3 and data[1] == "run":
        action = MENU_ACTIONS.get(data[2])
        if not action:
            return await callback.answer("Команда не найдена.", show_alert=True)
        if not _menu_action_allowed(action, user):
            return await callback.answer("Недостаточно прав.", show_alert=True)
        await callback.answer()
        if action[2]:
            return await callback.message.answer(
                f"📝 Использование: «{action[2]}»."
            )
        synthetic_message = callback.message.model_copy(
            update={
                "text": action[1],
                "from_user": callback.from_user,
                "reply_to_message": None,
            }
        )
        return await dp.feed_update(
            bot,
            Update(update_id=0, message=synthetic_message),
        )

    return await callback.answer("Кнопка не найдена.", show_alert=True)

# ---------- background tasks ----------
async def _fetch_btc_price():
    """Return current BTC price in USD from a working source, or None."""
    sources = [
        (
            "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd",
            lambda data: data["bitcoin"]["usd"],
        ),
        (
            "https://api.coinbase.com/v2/prices/BTC-USD/spot",
            lambda data: data["data"]["amount"],
        ),
    ]
    async with aiohttp.ClientSession() as session:
        for url, extract in sources:
            try:
                async with session.get(url, timeout=10) as r:
                    data = await r.json()
                    price = extract(data)
                    if price:
                        return int(float(price))
            except Exception:
                continue
    return None

async def btc_updater():
    global BTC
    while True:
        price = await _fetch_btc_price()
        if price is not None:
            BTC = price
        await asyncio.sleep(60)

async def business_income():
    while True:
        await asyncio.sleep(3600)
        users = await db.get_all_users()
        for u in users:
            if u["business"]:
                biz = get_ordinary_business(u["business"])
                await db.update_user(
                    u["id"],
                    biz=u["biz"] + biz["earn"] * max(u["bizlvl"], 1),
                )
            if u["matter_business"]:
                matter_biz = next(
                    (b for b in BUSINESSES if b["id"] == u["matter_business"]),
                    None,
                )
                if matter_biz:
                    await db.update_user(
                        u["id"],
                        matter_biz=u["matter_biz"] + matter_biz["earn"],
                    )

# ---------- middleware ----------
@dp.message.middleware()
async def user_middleware(handler, event: Message, data):
    user = await get_or_create(event)
    data["user"] = user
    username = event.from_user.username if event.from_user else None
    if username and user.get("username") != username:
        await db.update_user(user["id"], username=username)
        user["username"] = username
    message_text = event.text or event.caption or f"[{event.content_type}]"
    chat_type = "private" if event.from_user.id == event.chat.id else "group"
    print(
        f"{datetime.now():%Y-%m-%d %H:%M:%S} | "
        f"telegram_id={event.from_user.id} "
        f"database_id={user['id']} game_id={user['uid']} "
        f"player={user['tag']!r} chat_type={chat_type} "
        f"chat_id={event.chat.id} text={message_text!r}",
        flush=True,
    )
    if user["ban"]:
        await event.reply("ваш аккаунт заблокирован ⛔")
        return
    if user["settings_firstmsg"]:
        newbie_path = await get_newbie_path_text(user["id"])
        await event.reply(
            "я вижу ты новенький! Рад познакомиться. 📚\n"
            "Вот твой путь в игре — выполняй задания и получай награды.\n\n"
            f"{newbie_path}\n\n"
            "Чтобы вернуться к заданиям, нажми «🛤 Путь новичка».",
            reply_markup=main_keyboard()
        )
        await db.update_user(user["id"], settings_firstmsg=0)
        return
    if user["exp"] >= 24:
        user["exp"] = 1
        user["level"] += 1
        await db.update_user(user["id"], exp=1, level=user["level"])
        data["user"] = user
    return await handler(event, data)

# ---------- commands ----------
HELP_SECTIONS = {
    "help_fun": (
        "🍀 Развлекательные",
        "🍀 Развлекательные команды:\n"
        "🙊 Анекдот\n↪ Переверни [фраза]\n🔮 Шар [фраза]\n"
        "📊 Инфа [фраза]\n🔮 Шанс [фраза]\n⚖ Вероятность [фраза]\n"
        "⚖ Выбери [вариант] или [вариант2]",
    ),
    "help_games": (
        "🚀 Игры",
        "🚀 Игровые команды:\n"
        "🎲 Кубик [1-6]\n🎰 Казино [сумма]\n🏁 Гонка\n📈 Краш [коэффициент] [ставка]\n"
        "📉 Трейд [вверх/вниз] [сумма]\n🥛 Стаканчик [1-3] [сумма]\n🔦 Сейф [2 цифры]\n"
        "⛏ Копать железо/золото/алмазы\n🚕 Таксовать\n💻 Взломать\n🏕 Поход\n"
        "📦 Кейсы\n🦍 Босс\n🪐 Планеты\n🖨 Принтеры\n🔨 Аукцион",
    ),
    "help_misc": (
        "📌 Разное",
        "📌 Разные команды:\n"
        "💼 Работа\n📈 Бизнес\n🖨 Принтер\n🐒 Питомец\n🔋 Ферма\n🪐 Планета\n"
        "📦 Кейсы\n📜 Квесты\n🛤 Путь новичка\n👑 Рейтинг\n✒ Ник [имя]\n"
        "🔗 Рефералы\n🎁 Донат\n🏆 Топ\nℹ Квесты",
    ),
}

HELP_BUTTON_ROWS = [
    [("🍀 Развлекательные", "help:section:help_fun"),
     ("🚀 Игры", "help:section:help_games")],
    [("📌 Разное", "help:section:help_misc")],
]


def _help_keyboard():
    rows = [
        [InlineKeyboardButton(text=title, callback_data=data)
         for title, data in row]
        for row in HELP_BUTTON_ROWS
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _help_text(user):
    mention = _mention_name(user) if user.get("mention") else ""
    prefix = f"{mention}, " if mention else ""
    text = (
        f"{prefix}мои команды:\n\n"
        "💼 Бизнес:\n"
        "⠀⠀📈 Бизнес - статистика\n"
        "⠀⠀💵 Бизнес снять\n"
        "⠀⠀✅ Бизнес улучшить\n\n"
        "🖨 Принтер:\n"
        "⠀⠀💹 Принтер - статистика\n"
        "⠀⠀💷 Принтер снять\n"
        "⠀⠀🎨 Принтер заправить\n\n"
        "💞 Помощь:\n"
        "⠀⠀🍀 Развлекательные\n"
        "⠀⠀🚀 Игры\n"
        "⠀⠀📌 Разное\n\n"
        "💡 Основные:\n"
        "⠀⠀📒 Профиль\n"
        "⠀⠀💲 Баланс\n"
        "⠀⠀💰 Банк\n"
        "⠀⠀🚗 Магазин\n"
        "⠀⠀👔 Гардероб\n"
        "⠀⠀🎰 Казино\n\n"
        "📱 [вкл/выкл] - автоматические кнопки\n"
        "🆘 Репорт [фраза] - ошибки или пожелания"
    )
    if user.get("settings_adm", 0) >= 1:
        text += "\n\n🛡 Админка — команды управления: «Админка» или «Помощь админ»."
    return text


@dp.message(COMMAND_TEXT == "помощь")
@dp.message(COMMAND_TEXT == "📚 помощь")
@dp.message(COMMAND_TEXT.in_({"commands", "cmds", "menu", "начать"}))
@dp.message(Command("start", "help", "помощь", "команды", "меню", ignore_case=True))
async def cmd_help(msg: Message, user):
    await msg.reply(_help_text(user), reply_markup=_help_keyboard())


@dp.message(COMMAND_TEXT == "развлекательные")
async def cmd_help_fun(msg: Message, user):
    await reply(msg, HELP_SECTIONS["help_fun"][1])


@dp.message(COMMAND_TEXT == "игры")
async def cmd_help_games(msg: Message, user):
    await reply(msg, HELP_SECTIONS["help_games"][1])


@dp.message(COMMAND_TEXT == "разное")
async def cmd_help_misc(msg: Message, user):
    await reply(msg, HELP_SECTIONS["help_misc"][1])


@dp.callback_query(F.data.startswith("help:section:"))
async def handle_help_section(callback: CallbackQuery):
    section_id = callback.data.split(":", 2)[2]
    section = HELP_SECTIONS.get(section_id)
    if not section:
        return await callback.answer("Раздел не найден.", show_alert=True)
    await callback.answer()
    await callback.message.answer(section[1], reply_markup=_help_keyboard())

@dp.message(COMMAND_TEXT.in_({"путь", "путь новичка", "🛤 путь новичка"}))
async def cmd_newbie_path(msg: Message, user):
    await reply(msg, await get_newbie_path_text(user["id"]))

@dp.message(COMMAND_TEXT.regexp(r"^помощь\s+(.+)$"))
async def cmd_help_detail(msg: Message, user):
    topic = msg.text.split(maxsplit=1)[1].lower()
    if topic in ("админ", "админка", "администратора"):
        if user["settings_adm"] < 1:
            return await reply(msg, "раздел доступен только администраторам. 🔒")
        return await reply(msg, admin_help_text(user["settings_adm"]))
    details = {
        "переверни": 'Команда «Переверни» переворачивает введённый текст.',
        "шар": 'Команда «Шар» случайно отвечает на заданный вопрос.',
        "инфа": 'Команда «Инфа», «Шанс» или «Вероятность» показывает случайный шанс.',
        "выбери": 'Команда «Выбери» выбирает один из двух вариантов.',
        "казино": 'Команда «Казино» случайно меняет размер ставки. Можно поставить «всё».',
        "краш": 'Команда «Краш [коэффициент] [ставка]» выигрывает, если график достигает коэффициента.',
        "кубик": 'Команда «Кубик» сравнивает число со случайным от 1 до 6.',
        "трейд": 'Команда «Трейд вверх/вниз [сумма]» ставит на направление курса.',
        "стаканчик": 'Команда «Стаканчик [1-3] [сумма]» играет в напёрстки.',
        "работа": 'Команда «Работа» показывает вакансии; «Работа [номер]» устраивает на работу.',
        "бизнес": 'Команды «Бизнесы [номер]», «Бизнес», «Бизнес улучшить» и «Бизнес снять».',
        "реши": 'Команда «Реши» вычисляет пример с +, -, * или /.',
        "курс": 'Команда «Курс» показывает текущий курс биткоина.',
        "профиль": 'Команда «Профиль» показывает игровую статистику.',
        "баланс": 'Команда «Баланс» показывает деньги и ресурсы.',
        "банк": 'Команда «Банк [сумма]» пополняет счёт; «Банк снять [сумма]» снимает деньги.',
        "рейтинг": 'Команда «Рейтинг [количество]» покупает рейтинг за 250.000.000$ за единицу.',
        "ник": 'Команда «Ник [имя]» задаёт имя; «Ник вкл/выкл» переключает ссылку на профиль.',
        "магазин": 'Команда «Магазин» показывает категории товаров.',
        "продать": 'Команда «Продать [предмет]» продаёт имущество, ресурсы, рейтинг или биткоины.',
        "передать": 'Команда «Передать [ID] [сумма]» переводит деньги другому игроку.',
        "топ": 'Команда «Топ» показывает игроков с самым высоким рейтингом.',
        "топ деньги": 'Команда «Топ деньги» показывает игроков с самым большим балансом.',
        "брак": 'Команды «Брак [ID]», «Браки» и «Развод» управляют браком.',
        "дата": 'Команда «Дата [ID]» показывает дату регистрации игрока.',
        "репорт": 'Команда «Репорт [текст]» отправляет сообщение владельцу бота.',
        "правила": 'Команда «Правила» или /rules показывает правила бота.',
        "rules": 'Команда «Правила» или /rules показывает правила бота.',
        "босс": 'Команды «Босс», «Босс удар» и «Босс сила [1-50]».',
        "кейс": 'Команды «Кейсы [номер] [количество]», «Кейс открыть [номер] [количество]» и «Кейс инфо [номер]».',
        "принтер": 'Команды «Принтеры [номер]», «Принтер», «Принтер снять» и «Принтер заправить».',
        "планеты": 'Команда «Планеты» показывает список; «Планета» отображает прогресс, а «Планета изучить» начинает следующий уровень.',
        "квесты": 'Команда «Квесты» показывает доступные задания и прогресс.',
        "путь": 'Команда «Путь новичка» показывает этапы обучения, прогресс и награды. Выполненные игровые действия засчитываются автоматически.',
        "гонка": 'Команда «Гонка» запускает заезд; для квеста нужно выиграть 10 раз подряд.',
        "аукцион": 'Если владелец включил аукцион, команда «Аукцион» открывает торги на 2 минуты; «Аукцион ставка [сумма]» подаёт ставку, а «Гардероб» показывает выигранную одежду.',
        "тотем": 'Команда «Тотем» показывает уровень, а «Тотем улучшить» покупает следующий уровень.',
        "капча": 'Команда «Капча» задаёт пример; ответ отправляется командой «Капча [число]».',
        "гардероб": 'Команда «Гардероб» показывает одежду, выигранную на аукционе.',
    }
    text = details.get(topic)
    if text:
        await reply(msg, f"📖 {text}")

RULES_TEXT = (
    "📜 <b>Правила Bot Gorilla</b>\n"
    "<i>Что разрешено, что запрещено и какие наказания действуют.</i>\n"
    "\n"
    "🚫 <b>Основные правила</b>\n"
    "\n"
    "1️⃣ <b>Сделки за реальные ценности</b>\n"
    "Запрещены покупка, продажа, обмен, передача и <b>попытки таких действий</b> "
    "с игровой валютой, аккаунтами, бустом, услугами или внутриигровыми предметами "
    "за реальные ценности вне официального магазина Bot Gorilla. Обмен «$ на GB» внутри игры разрешён.\n"
    "\n"
    "2️⃣ <b>Автоматизация и аккаунты</b>\n"
    "Запрещены скрипты, кликеры, сторонние боты и передача игрового аккаунта. "
    "Одному человеку разрешено до <b>4 аккаунтов</b>: 1 основной и не более 3 дополнительных.\n"
    "\n"
    "3️⃣ <b>Использование багов</b>\n"
    "Запрещено осознанно использовать ошибки бота для выгоды и передавать полученное "
    "через баг другим. Если нашли баг — прекратите и отправьте «Репорт [описание]».\n"
    "\n"
    "4️⃣ <b>Мошенничество и обман</b>\n"
    "Запрещены скам, умышленный обман, поддельные доказательства и махинации с оплатами.\n"
    "\n"
    "5️⃣ <b>Просьбы от имени администрации</b>\n"
    "Администрация не просит переводить валюту на личный профиль — такие просьбы подозрительны.\n"
    "\n"
    "6️⃣ <b>Оскорбления и травля</b>\n"
    "Запрещены оскорбления, угрозы, травля, дискриминация и другое токсичное поведение.\n"
    "\n"
    "7️⃣ <b>Флуд и спам</b> — запрещены в комментариях, беседах и репортах.\n"
    "\n"
    "8️⃣ <b>Комментарии от сообщества</b> — нельзя писать от имени группы/сообщества.\n"
    "\n"
    "9️⃣ <b>Посторонняя реклама</b> — запрещена, если не относится к Bot Gorilla.\n"
    "\n"
    "🔟 <b>Никнеймы</b> — без мата, оскорблений, рекламы и мешающих символов.\n"
    "\n"
    "1️⃣1️⃣ <b>Помощь нарушителям</b>\n"
    "Запрещено осознанно скрывать нарушение, сохранять незаконную выгоду, "
    "подделывать доказательства и обходить блокировку.\n"
    "\n"
    "1️⃣2️⃣ <b>Фиктивные сделки с одеждой</b> — запрещены.\n"
    "\n"
    "1️⃣3️⃣ <b>Искусственный онлайн</b> — запрещено поддерживать статус «в сети» для выгоды.\n"
    "\n"
    "1️⃣4️⃣ <b>Игровые ценности</b> — не привязаны к реальным деньгам.\n"
    "\n"
    "1️⃣5️⃣ <b>Перенос прогресса</b> — администрация не переносит прогресс на другой аккаунт.\n"
    "\n"
    "1️⃣6️⃣ <b>Официальные покупки</b> — только через официальный сайт проекта.\n"
    "\n"
    "🌍 <b>Где действуют правила</b>\n"
    "Нарушения, связанные с игрой (баги, мошенничество, обход блокировок), оцениваются везде. "
    "Правила общения действуют на площадках проекта и в чатах, где есть бот.\n"
    "\n"
    "⚖ <b>Если не согласны с наказанием</b>\n"
    "Отправьте репорт с игровым ID, причиной/датой блокировки и обоснованием.\n"
    "\n"
    "🔗 <b>Документы:</b>\n"
    "<a href=\"https://gorillabot.ru/agreement.pdf\">Пользовательское соглашение</a> · "
    "<a href=\"https://gorillabot.ru/privacy.pdf\">Политика конфиденциальности</a> · "
    "<a href=\"https://gorillabot.ru\">Официальный сайт</a>\n"
    "\n"
    "⚠️ Незнание правил не освобождает от ответственности. "
    "За действия на аккаунте отвечает его владелец."
)


@dp.message(COMMAND_TEXT.in_({"rules", "/rules", "правила"}))
async def cmd_rules(msg: Message, user):
    await reply(msg, RULES_TEXT)


@dp.message(COMMAND_TEXT.regexp(r"^переверни\s(.+)$"))
async def cmd_reverse(msg: Message, user):
    m = msg.text.split(" ", 1)[1]
    out = "".join(ROTATE_TEXT.get(c.lower(), c) for c in m)
    await reply(msg, f'🔄 держи: "{out[::-1]}"')

@dp.message(COMMAND_TEXT == "анекдот")
async def cmd_joke(msg: Message, user):
    jokes = [
        "Разговаривают два американца:\n— У этих русских не только душа другая. Они и устроены по-другому.\n— ?\n— Я сам слышал, как один сказал другому: «Одень ты на х@й шапку, а то уши замёрзнут».",
        "Бывает, борешься за что-то, борешься, а потом понимаешь: «А пошло оно всё на х@й!» И жить становится намного проще.",
        "«А это точно поможет?» — недоверчиво спрашивала царевна Несмеяна, поднося к губам какую-то самокрутку.",
    ]
    await reply(msg, f"😂 анекдот:\n\n{pick(jokes)}")

@dp.message(COMMAND_TEXT.regexp(r"^шар\s(.+)$"))
async def cmd_ball(msg: Message, user):
    phrases = ['перспективы не очень хорошие','сейчас нельзя предсказать','пока не ясно','знаки говорят - "Да"',
               'знаки говорят - "Нет"','можешь быть уверен в этом','мой ответ - "нет"','мой ответ - "да"','бесспорно']
    await reply(msg, pick(phrases))

@dp.message(COMMAND_TEXT.regexp(r"^(инфа|шанс|вероятность)\s(.+)$"))
async def cmd_chance(msg: Message, user):
    await reply(msg, f"🔮 {pick(['шанс этого','мне кажется около'])} {random.randint(0,100)}%")

@dp.message(COMMAND_TEXT.regexp(r"^выбери\s(.+)\sили\s(.+)$"))
async def cmd_choose(msg: Message, user):
    await reply(msg, f"🤔 {pick([f'конечно {random.randint(1,2)} вариант', f'мне кажется, что {random.randint(1,2)} вариант лучше'])}")

@dp.message(COMMAND_TEXT == "донат")
async def cmd_donate(msg: Message, user):
    await reply(msg, "узнать список товаров и купить донат в автоматическом режиме можно на нашем сайте: https://www.donationalerts.com/r/teenloff ✅")

@dp.message(COMMAND_TEXT.in_({"профиль", "проф"}))
async def cmd_profile(msg: Message, user):
    text = (
        f"🔎 ID: {user['uid']}\n"
        f"💰 Денег: {sp(user['balance'])}$\n"
        f"💳 В банке: {sp(user['bank'])}$\n"
        f"💽 Биткоинов: {sp(user['btc'])}฿\n"
        f"💠 GB: {sp(user['gb'])}\n"
        f"🌌 Материи: {sp(user['matter'])}\n"
        f"👑 Рейтинг: {sp(user['rating'])}\n"
    )
    if user["work"]:
        text += f"👔 Работа: {WORKS[user['work']-1]['name']}\n"
    if user["marriage_partner"]:
        partner = await db.get_user_by_uid(user["marriage_partner"])
        if partner:
            text += f"👬 Партнер: {partner['tag']}\n"
    text += f"🌟 Уровень: {user['level']} [{user['exp']}/24]\n"
    has_props = any([user["transport_car"],user["transport_yacht"],user["transport_airplane"],user["transport_helicopter"],
                     user["realty_home"],user["realty_apartment"],user["misc_phone"],user["misc_farm"],user["business"],user["matter_business"],user["misc_pet"]])
    if has_props:
        text += "\n🔑 Имущество:\n"
        if user["transport_car"]: text += f"⠀🚗 Машина: {CARS[user['transport_car']-1]['name']}\n"
        if user["transport_yacht"]: text += f"⠀🛥 Яхта: {YACHTS[user['transport_yacht']-1]['name']}\n"
        if user["transport_airplane"]: text += f"⠀🛩 Самолёт: {AIRPLANES[user['transport_airplane']-1]['name']}\n"
        if user["transport_helicopter"]: text += f"⠀🚁 Вертолёт: {HELICOPTERS[user['transport_helicopter']-1]['name']}\n"
        if user["realty_home"]: text += f"⠀🏠 Дом: {HOMES[user['realty_home']-1]['name']}\n"
        if user["realty_apartment"]: text += f"⠀🌇 Квартира: {APARTMENTS[user['realty_apartment']-1]['name']}\n"
        if user["misc_phone"]: text += f"⠀📱 Телефон: {PHONES[user['misc_phone']-1]['name']}\n"
        if user["misc_pet"]: text += f"⠀🐌 Питомец: {PETS[user['misc_pet']-1]['name']}\n"
        if user["misc_farm"]: text += f"⠀🔋 Фермы: {FARMS[user['misc_farm']-1]['name']} (x{user['farms']})\n"
        if user["business"]:
            business = get_ordinary_business(user["business"])
            text += f"⠀{business['icon']} {business['name']}\n"
        if user["matter_business"]: text += f"⠀{BUSINESSES[user['matter_business']-1]['icon']} {BUSINESSES[user['matter_business']-1]['name']}\n"
    text += f"\n📗 Дата регистрации: {user['regDate']}"
    path_notice = await record_newbie_step(user["id"], 1)
    await reply(msg, f"👤 твой профиль:\n{text}" + (f"\n\n{path_notice}" if path_notice else ""))

@dp.message(COMMAND_TEXT == "баланс")
async def cmd_balance(msg: Message, user):
    text = f"на руках {sp(user['balance'])}$ 💸"
    if user["bank"]: text += f"\n💳 В банке {sp(user['bank'])}$"
    if user["btc"]: text += f"\n💽 Биткоинов {sp(user['btc'])}฿"
    if user["gb"]: text += f"\n💠 GB {sp(user['gb'])}"
    if user["matter"]: text += f"\n🌌 Материи {sp(user['matter'])}"
    if user["zhelezo"]: text += f"\n🎛 {user['zhelezo']} железа"
    if user["zoloto"]: text += f"\n🏵 {user['zoloto']} золота"
    if user["almaz"]: text += f"\n💎 {user['almaz']} алмаза"
    await reply(msg, text)

@dp.message(COMMAND_TEXT.regexp(r"^банк$"))
async def cmd_bank(msg: Message, user):
    if user["bank"] < 1:
        await reply(msg, "🏦 ваш банковский счет пуст. 😒")
    else:
        await reply(msg, f"на балансе в банке {user['bank']}$\n✍🏻 Введите \"Банк [кол-во]\" для пополнения")

@dp.message(COMMAND_TEXT.regexp(r"^банк\s+снять\s+(.+)$"))
async def cmd_bank_withdraw(msg: Message, user):
    val = parse_money(msg.text.lower().split("снять",1)[1].strip(), user["bank"])
    if val is None or val <= 0:
        return
    if val > user["bank"]:
        return await reply(msg, "у вас нет данной суммы. 😒")
    await db.update_user(user["id"], balance=user["balance"]+val, bank=user["bank"]-val)
    await reply(msg, f"вы сняли {sp(val)}$ 💸\n💳 Остаток: {sp(user['bank']-val)}$\n💰 Баланс: {sp(user['balance']+val)}$")

@dp.message(COMMAND_TEXT.regexp(r"^банк\s+(.+)$"))
async def cmd_bank_deposit(msg: Message, user):
    val = parse_money(msg.text.lower().split("банк",1)[1].strip(), user["balance"])
    if val is None:
        return
    if val > user["balance"]:
        return await reply(msg, "на вашем балансе нет столько денег. 😯")
    await db.update_user(user["id"], balance=user["balance"]-val, bank=user["bank"]+val)
    path_notice = await record_newbie_step(user["id"], 6, val)
    await reply(
        msg,
        f"вы положили в банк {sp(val)}$ 😯\n💰 На руках {sp(user['balance']-val)}$"
        + (f"\n\n{path_notice}" if path_notice else ""),
    )

@dp.message(COMMAND_TEXT.regexp(r"^передать\s+(\d+)\s+(.+)$"))
async def cmd_transfer(msg: Message, user):
    parts = msg.text.split()
    uid = int(parts[1])
    val = parse_money(parts[2], user["balance"])
    if val is None:
        return
    if val > user["balance"]:
        return await reply(msg, f"недостаточно денег\n💰 Баланс: {sp(user['balance'])}$")
    target = await db.get_user_by_uid(uid)
    if not target or target["uid"] == user["uid"]:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    if not target["settings_trade"]:
        return await reply(msg, "этому игроку запрещены переводы 😒")
    if not await db.transfer_balance(user["id"], target["id"], val):
        return await reply(msg, f"недостаточно денег\n💰 Баланс: {sp(user['balance'])}$")
    await record_quest(user["id"], 8)
    text = f"вы перевели {target['tag']} {sp(val)}$ 😯\n💰 Ваш баланс: {sp(user['balance']-val)}$"
    if target["notifications"]:
        delivered = await notify_user(
            target,
            f"[УВЕДОМЛЕНИЕ]\nИгрок {user['tag']} перевёл вам {sp(val)}$!\n"
            'Введите «Уведомления выкл», чтобы отключить уведомления.',
        )
        if not delivered:
            text += "\nУведомление получателю не доставлено."
    await reply(msg, text)

@dp.message(COMMAND_TEXT.regexp(r"^уведомления\s+(выкл|вкл)$"))
async def cmd_notifications(msg: Message, user):
    enabled = msg.text.split()[1].lower() == "вкл"
    await db.update_user(user["id"], notifications=int(enabled))
    await reply(msg, f"уведомления {'включены! 🔔' if enabled else 'отключены! 🔕'}")

@dp.message(COMMAND_TEXT == "рейтинг")
async def cmd_rating(msg: Message, user):
    await reply(msg, f"ваш рейтинг: {sp(user['rating'])}👑")

@dp.message(COMMAND_TEXT.regexp(r"^рейтинг\s+(\d+)$"))
async def cmd_rating_buy(msg: Message, user):
    n = int(msg.text.split()[1])
    cost = n * 250000000
    if cost > user["balance"]:
        return await reply(msg, "у вас недостаточно денег. 😒")
    await db.update_user(user["id"], balance=user["balance"]-cost, rating=user["rating"]+n)
    await reply(msg, f"вы повысили рейтинг на {sp(n)}👑 за {sp(cost)}$")

@dp.message(COMMAND_TEXT.regexp(r"^ник\s+(вкл|выкл)$"))
async def cmd_nick_toggle(msg: Message, user):
    mode = msg.text.split()[1].lower()
    val = 1 if mode == "вкл" else 0
    await db.update_user(user["id"], mention=val)
    await reply(msg, f"🔗 гиперссылка {'включена' if val else 'отключена'}!")

@dp.message(COMMAND_TEXT.regexp(r"^ник\s+(.+)$"))
async def cmd_nick(msg: Message, user):
    nick = msg.text.split(" ", 1)[1]
    if len(nick) > user["nicklimit"]:
        return await reply(msg, "вы указали длинный ник. 😒")
    await db.update_user(user["id"], tag=nick)
    await reply(msg, f"{pick(['фантастический','крутой','классный','прикольный'])} ник! 🙂")

@dp.message(COMMAND_TEXT == "магазин")
async def cmd_shop(msg: Message, user):
    await reply(msg,
        "разделы магазина:\n\n🚙 Транспорт:\n⠀🚗 Машины\n⠀🛥 Яхты\n⠀🛩 Самолеты\n⠀🚁 Вертолеты\n\n"
        "🏘 Недвижимость:\n⠀🏠 Дома\n⠀🌇 Квартиры\n\n📌 Остальное:\n🐌 Питомцы\n📱 Телефоны\n⭐ Фермы\n"
        "👑 Рейтинг [кол-во] - $250 млн\n💼 Бизнесы\n💽 Биткоин [кол-во]\n"
        "🖨 Принтеры\n📦 Кейсы\n🪐 Планеты\n\n"
        "🔎 Для покупки используйте \"[категория] [номер]\"."
    )

# ----- продажа -----
@dp.message(COMMAND_TEXT.regexp(r"^продать\s+(.+)$"))
async def cmd_sell(msg: Message, user):
    item = msg.text.split(" ", 1)[1].lower()
    if "коллайдер" in item or item == "бизнес 9":
        if not user["matter_business"]:
            return await reply(msg, "у вас нет адронного коллайдера. 😒")
        biz = BUSINESSES[user["matter_business"]-1]
        refund = int(biz["cost"] * 0.85)
        total_matter = refund + user["matter_biz"]
        await db.update_user(
            user["id"],
            matter=user["matter"] + total_matter,
            matter_business=0,
            matter_biz=0,
        )
        return await reply(
            msg,
            f"вы продали «{biz['name']}» за {sp(refund)} материи."
            + (
                f"\nТакже получено {sp(user['matter_biz'])} материи с его счёта."
                if user["matter_biz"]
                else ""
            ),
        )
    mapping = {
        "машин": ("transport_car", CARS),
        "яхт": ("transport_yacht", YACHTS),
        "самол": ("transport_airplane", AIRPLANES),
        "вертол": ("transport_helicopter", HELICOPTERS),
        "дом": ("realty_home", HOMES),
        "квартир": ("realty_apartment", APARTMENTS),
        "телефон": ("misc_phone", PHONES),
        "питом": ("misc_pet", PETS),
        "ферм": ("misc_farm", FARMS),
        "бизнес": ("business", BUSINESSES),
    }
    for key, (field, arr) in mapping.items():
        if key in item:
            idx = user[field]
            if not idx:
                return await reply(msg, f"у вас нет этого. 😒")
            owned_item = (
                get_ordinary_business(idx) if field == "business" else arr[idx-1]
            )
            cost = int(owned_item["cost"] * 0.85)
            if field == "misc_farm":
                cost *= user["farms"]
            updates = {field: 0, "balance": user["balance"] + cost}
            if field == "misc_pet":
                updates["pet_lvl"] = 0
                updates["pet_poterl"] = 0
            if field == "business":
                updates["bizlvl"] = 0
            if field == "misc_farm":
                updates["farms"] = 0
                updates["btc"] = user["btc"] + int(user["farm_btc"] or 0)
                updates["farm_btc"] = 0
            await db.update_user(user["id"], **updates)
            if field == "misc_farm":
                await record_farm_sale(user["id"], idx, user["farms"])
            return await reply(msg, f"вы продали за {sp(cost)}$ 💰")
    if "рейтинг" in item:
        amount = parse_money(item.replace("рейтинг", "").strip())
        if amount is None or amount > user["rating"]:
            return await reply(msg, "у вас недостаточно рейтинга 😒")
        total = amount * 150000000
        await db.update_user(
            user["id"], balance=user["balance"] + total, rating=user["rating"] - amount
        )
        return await reply(msg, f"вы продали {sp(amount)} рейтинга за {sp(total)}$ 👑")
    if "желез" in item:
        if user["zhelezo"] < 1: return await reply(msg, "у Вас нет железа. ⚠")
        total = user["zhelezo"]*15000
        await db.update_user(user["id"], balance=user["balance"]+total, zhelezo=0)
        return await reply(msg, f"вы продали {user['zhelezo']} железа за {sp(total)}$ ✅")
    if "алмаз" in item:
        if user["almaz"] < 1: return await reply(msg, "у Вас нет алмазов. ⚠")
        total = user["almaz"]*100000
        await db.update_user(user["id"], balance=user["balance"]+total, almaz=0)
        return await reply(msg, f"вы продали {user['almaz']} алмазов за {sp(total)}$ ✅")
    if "золот" in item:
        if user["zoloto"] < 1: return await reply(msg, "у Вас нет золота. ⚠")
        total = user["zoloto"]*50000
        await db.update_user(user["id"], balance=user["balance"]+total, zoloto=0)
        return await reply(msg, f"вы продали {user['zoloto']} золота за {sp(total)}$ ✅")
    if "биткоин" in item:
        if user["btc"] < 1: return await reply(msg, "недостаточно биткоинов. 😒")
        total = BTC * user["btc"]
        await db.update_user(user["id"], balance=user["balance"]+total, btc=0)
        return await reply(msg, f"вы продали {user['btc']}₿ за {sp(total)}$ 💸")

# ----- покупка транспорта/недвижимости -----
def make_buy_handler(regex, field, items):
    @dp.message(COMMAND_TEXT.regexp(regex))
    async def handler(msg: Message, user):
        parts = msg.text.split()
        if len(parts) < 2:
            lines = "\n".join(f"{'🔹' if user[field]==i['id'] else '🔸'} {i['id']}. {i['name']} ({sp(i['cost'])}$)" for i in items)
            return await reply(msg, f"🛒 {lines}\n\nДля покупки введите \"{parts[0]} [номер]\"")
        try:
            num = int(parts[1])
        except:
            return
        item = next((i for i in items if i["id"] == num), None)
        if not item: return
        if user[field]:
            return await reply(msg, f"у вас уже есть ({items[user[field]-1]['name']}), введите \"Продать\". 😒")
        if user["balance"] < item["cost"]:
            return await reply(msg, "недостаточно денег. 😒")
        await db.update_user(user["id"], balance=user["balance"]-item["cost"], **{field: item["id"]})
        await reply(msg, f"вы купили \"{item['name']}\" за {sp(item['cost'])}$ 🛒")

make_buy_handler(r"^(машины|машина)(\s\d+)?$", "transport_car", CARS)
make_buy_handler(r"^(яхты|яхта)(\s\d+)?$", "transport_yacht", YACHTS)
make_buy_handler(r"^(самолёт|самолет|самолёты|самолеты)(\s\d+)?$", "transport_airplane", AIRPLANES)
make_buy_handler(r"^(вертолёт|вертолет|вертолёты|вертолеты)(\s\d+)?$", "transport_helicopter", HELICOPTERS)
make_buy_handler(r"^(дом|дома)(\s\d+)?$", "realty_home", HOMES)
make_buy_handler(r"^(квартира|квартиры)(\s\d+)?$", "realty_apartment", APARTMENTS)
make_buy_handler(r"^(телефон|телефоны)(\s\d+)?$", "misc_phone", PHONES)

@dp.message(COMMAND_TEXT.regexp(r"^питомцы(\s\d+)?$"))
async def cmd_buy_pet(msg: Message, user):
    parts = msg.text.split()
    if len(parts) < 2:
        lines = "\n".join(f"{i['id']}. {i['name']} ({sp(i['cost'])}$)" for i in PETS)
        return await reply(msg, f"🐾 питомцы:\n{lines}\n\nДля покупки: \"Питомцы [номер]\"")
    try: num = int(parts[1])
    except: return
    item = next((p for p in PETS if p["id"]==num), None)
    if not item: return
    if user["misc_pet"]:
        return await reply(msg, "у Вас уже есть питомец. 😒")
    if user["balance"] < item["cost"]:
        return await reply(msg, f"вам нужно {sp(item['cost'])}$ для покупки. 😒")
    await db.update_user(user["id"], balance=user["balance"]-item["cost"], misc_pet=item["id"], pet_lvl=1)
    await reply(msg, "вы успешно купили себе питомца, отправляйте его в поход и прокачивайте его уровень. 😯")

@dp.message(COMMAND_TEXT == "питомец")
async def cmd_pet_info(msg: Message, user):
    if user["misc_pet"] < 1:
        return await reply(msg, "у Вас нет питомца. 😒")
    pet = PETS[user["misc_pet"]-1]
    upd = PETSUPD[user["misc_pet"]-1]["cost"] * user["pet_lvl"]
    await reply(msg, f"информация:\n🐌 Питомец: «{pet['name']}»\n💳 Стоимость улучшения: {sp(upd)}$\n🌟 Уровень: {user['pet_lvl']}")

@dp.message(COMMAND_TEXT == "питомец улучшить")
async def cmd_pet_upgrade(msg: Message, user):
    if user["misc_pet"] < 1:
        return await reply(msg, "у Вас нет питомца. 😒")
    price = PETSUPD[user["misc_pet"]-1]["cost"] * user["pet_lvl"]
    if user["balance"] < price:
        return await reply(msg, "недостаточно денег. 😒")
    await db.update_user(user["id"], balance=user["balance"]-price, pet_lvl=user["pet_lvl"]+1)
    await reply(msg, f"питомец прокачен до {user['pet_lvl']+1} уровня за {sp(price)}$\n💰 Баланс: {sp(user['balance']-price)}$")

@dp.message(COMMAND_TEXT == "питомец поход")
async def cmd_pet_hike(msg: Message, user):
    if user["misc_pet"] < 1:
        return await reply(msg, "у Вас нет питомца. 😒")
    if db.timer_active(user, "timers_poxod"):
        return await reply(msg, "вы сможете отправить питомца в поход через 60 минут. 😒")
    cash = random.randint(736, 2879)
    await db.update_user(user["id"], balance=user["balance"]+cash)
    await db.set_timer(user["id"], "timers_poxod", 3600)
    await reply(msg, f"ваш питомец нашёл в походе {sp(cash)}$. Улучшайте своего питомца! 😯")

@dp.message(COMMAND_TEXT == "поход")
async def cmd_hike(msg: Message, user):
    if db.timer_active(user, "timers_poxod2"):
        return await reply(msg, "вы сегодня уже были в походе. 😒")
    prize = random.randint(1, 8)
    rewards = {
        1: ("balance", 50000, "50.000$"),
        2: ("btc", 1000, "1.000₿"),
        3: ("rating", 5, "5👑"),
        4: ("rating", 1, "1👑"),
        5: ("rating", 10, "10👑"),
        6: ("rating", 2, "2👑"),
        7: ("rating", 3, "3👑"),
        8: ("rating", 4, "4👑"),
    }
    field, amount, label = rewards[prize]
    await db.update_user(user["id"], **{field: user[field] + amount})
    await db.set_timer(user["id"], "timers_poxod2", 86400)
    await reply(msg, f"находясь в походе, вы нашли {label} 😯")

# ----- бизнес -----
@dp.message(COMMAND_TEXT.regexp(r"^бизнесы(\s\d+)?$"))
@dp.message(COMMAND_TEXT.regexp(r"^бизнес\s+\d+$"))
async def cmd_buy_biz(msg: Message, user):
    parts = msg.text.split()
    if len(parts) < 2:
        lines = []
        for biz in BUSINESSES:
            is_owned = (
                user["matter_business"] == biz["id"]
                if biz.get("second_business")
                else user["business"] == biz["id"]
            )
            cost_currency = "материи" if biz.get("currency") == "matter" else "$"
            income_currency = "материи" if biz.get("currency") == "matter" else "$"
            lines.append(
                f"{'🔸' if is_owned else '🔹'} {biz['id']}. {biz['name']}: "
                f"{sp(biz['cost'])} {cost_currency}\n"
                f"⠀ ⠀Прибыль: {sp(biz['earn'])} {income_currency}/час"
            )
        legacy_note = ""
        if user["business"] == LEGACY_BUSINESS_9["id"]:
            legacy_note = (
                f"\n\n💼 Ваш прежний обычный бизнес сохранён: "
                f"{LEGACY_BUSINESS_9['name']}."
            )
        return await reply(
            msg,
            "🏢 бизнесы:\n" + "\n\n".join(lines)
            + "\n\n💡 Можно иметь только один обычный бизнес."
            + "\n🆕 Адронный коллайдер можно использовать как второй."
            + legacy_note
            + "\n🛒 Для покупки введите «Бизнес [номер]».",
        )
    try: num = int(parts[1])
    except: return
    biz = next((b for b in BUSINESSES if b["id"]==num), None)
    if not biz: return
    if biz.get("second_business"):
        if user["matter_business"]:
            return await reply(msg, "у вас уже есть адронный коллайдер. 😒")
        if user["matter"] < biz["cost"]:
            return await reply(msg, "недостаточно материи. 😒")
        await db.update_user(
            user["id"],
            matter=user["matter"] - biz["cost"],
            matter_business=biz["id"],
            matter_biz=0,
        )
        return await reply(
            msg,
            f"вы купили «{biz['name']}» за {sp(biz['cost'])} материи 🛒"
            "\nЭтот бизнес можно использовать вместе с обычным.",
        )
    if user["business"]:
        business = get_ordinary_business(user["business"])
        return await reply(msg, f"у вас уже есть бизнес ({business['name']}), введите \"Продать бизнес\". 😒")
    if user["balance"] < biz["cost"]:
        return await reply(msg, "недостаточно денег. 😒")
    await db.update_user(user["id"], balance=user["balance"]-biz["cost"], business=biz["id"], bizlvl=1)
    await reply(msg, f"вы купили \"{biz['name']}\" за {sp(biz['cost'])}$ 🛒")

@dp.message(COMMAND_TEXT == "бизнес")
async def cmd_biz_info(msg: Message, user):
    if not user["business"] and not user["matter_business"]:
        return await reply(msg, "у Вас нет бизнеса! 😒\nДля выбора отправьте «Бизнесы»")
    sections = []
    if user["business"]:
        biz = get_ordinary_business(user["business"])
        lvlcash = biz["earn"] * user["bizlvl"]
        updprice = int(biz["cost"] * 2) * user["bizlvl"]
        sections.append(
            f"🏢 {biz['name']}:\n"
            f"💸 Прибыль: {sp(lvlcash)}$/час\n"
            f"💰 На счёте: {sp(user['biz'])}$\n"
            f"🌟 Уровень: {user['bizlvl']}\n"
            f"✅ Стоимость улучшения: {sp(updprice)}$"
        )
    if user["matter_business"]:
        biz = BUSINESSES[user["matter_business"]-1]
        sections.append(
            f"🌌 {biz['name']}:\n"
            f"💠 Прибыль: {sp(biz['earn'])} материи/час\n"
            f"💠 На счёте: {sp(user['matter_biz'])} материи\n"
            "🆕 Можно иметь вместе с обычным бизнесом."
        )
    await reply(msg, "статистика бизнеса:\n\n" + "\n\n".join(sections))

@dp.message(COMMAND_TEXT == "бизнес улучшить")
async def cmd_biz_upgrade(msg: Message, user):
    if not user["business"]:
        if user["matter_business"]:
            return await reply(msg, "адронный коллайдер нельзя улучшить. 😒")
        return await reply(msg, "у Вас нет бизнеса! 😒")
    biz = get_ordinary_business(user["business"])
    price = int(biz["cost"] * 2) * user["bizlvl"]
    if user["balance"] < price:
        return await reply(msg, "недостаточно денег. 😒")
    await db.update_user(user["id"], balance=user["balance"]-price, bizlvl=user["bizlvl"]+1)
    await reply(msg, f"вы успешно улучшили бизнес. 😯\n💰 Баланс: {sp(user['balance']-price)}$")

@dp.message(COMMAND_TEXT == "бизнес снять")
async def cmd_biz_withdraw(msg: Message, user):
    if not user["business"] and not user["matter_business"]:
        await record_quest(user["id"], 5, success=False)
        return await reply(msg, "у Вас нет бизнеса! 😒")
    cash_amount = user["biz"] if user["business"] else 0
    matter_amount = user["matter_biz"] if user["matter_business"] else 0
    if not cash_amount and not matter_amount:
        await record_quest(user["id"], 5, success=False)
        return await reply(msg, "у вас нет денег на счёте этого бизнеса. 😒")
    await db.update_user(
        user["id"],
        balance=user["balance"] + cash_amount,
        matter=user["matter"] + matter_amount,
        biz=0,
        matter_biz=0,
    )
    await record_quest(user["id"], 5)
    payouts = []
    if cash_amount:
        payouts.append(f"{sp(cash_amount)}$")
    if matter_amount:
        payouts.append(f"{sp(matter_amount)} материи")
    await reply(msg, f"вы сняли со счёта бизнеса {' и '.join(payouts)} 😯")

# ----- работа -----
@dp.message(COMMAND_TEXT.regexp(r"^работа\s+(\d+)$"))
async def cmd_take_job(msg: Message, user):
    if user["work"]:
        return await reply(msg, f"👔 ваша профессия — {WORKS[user['work']-1]['name']}")
    n = int(msg.text.split()[1])
    work = next((w for w in WORKS if w["id"]==n), None)
    if not work: return
    if work["requiredLevel"] > user["level"]:
        return await reply(msg, "вы не можете устроиться на эту работу! ⚠")
    await db.update_user(user["id"], work=work["id"])
    path_notice = await record_newbie_step(user["id"], 3)
    await reply(
        msg,
        f"вы устроились работать - {work['name']}\n👔 Введите \"Работать\""
        + (f"\n\n{path_notice}" if path_notice else ""),
    )

@dp.message(COMMAND_TEXT == "работа")
async def cmd_jobs(msg: Message, user):
    if user["work"]:
        return await reply(msg, f"👔 ваша профессия — {WORKS[user['work']-1]['name']}")
    lines = "\n".join(f"🔹 {w['id']}. {w['name']} - зарплата ~{sp(w['max'])}$" for w in WORKS)
    await reply(msg, f"👔 профессии:\n{lines}\n\nДля трудоустройства: \"Работа [номер]\"")

@dp.message(COMMAND_TEXT == "работать")
async def cmd_work(msg: Message, user):
    if not user["work"]:
        return await reply(msg, "вы нигде не работаете 😩\nДля трудоустройства введите \"Работа\" 👔")
    if db.timer_active(user, "timers_hasWorked"):
        return await reply(msg, "рабочий день закончен.\n⏳ Вы сможете работать через 10 минут")
    work = WORKS[user["work"]-1]
    earn = random.randint(work["min"], work["max"])
    await db.update_user(user["id"], balance=user["balance"]+earn, exp=user["exp"]+1)
    await db.set_timer(user["id"], "timers_hasWorked", 600)
    path_notice = await record_newbie_step(user["id"], 4)
    await reply(
        msg,
        f"рабочий день закончен\n💵 Вы заработали {sp(earn)}$"
        + (f"\n\n{path_notice}" if path_notice else ""),
    )

@dp.message(COMMAND_TEXT == "уволиться")
async def cmd_fire(msg: Message, user):
    if not user["work"]:
        return await reply(msg, "вы нигде не работаете 😒")
    await db.update_user(user["id"], work=0)
    await reply(msg, "вы уволились со своей работы 👔")

# ----- игры -----
@dp.message(COMMAND_TEXT.regexp(r"^(кубик|куб)\s+([1-6])$"))
async def cmd_dice(msg: Message, user):
    if db.timer_active(user, "timers_dice"):
        return await reply(msg, "подожди немного перед следующей игрой. ⏳")
    await db.set_timer(user["id"], "timers_dice", 60)
    n = int(msg.text.split()[1])
    r = random.randint(1, 6)
    if r == n:
        await db.update_user(user["id"], balance=user["balance"]+2000000)
        await record_quest(user["id"], 4)
        return await reply(msg, "вы угадали! Приз 2.000.000$ 🎉")
    await record_quest(user["id"], 4, success=False)
    await reply(msg, f"не угадали\n🎲 Выпало число {r}")

@dp.message(COMMAND_TEXT.regexp(r"^казино\s+(.+)$"))
async def cmd_casino(msg: Message, user):
    val = parse_money(msg.text.split(" ",1)[1], user["balance"])
    if val is None: return
    if val > user["balance"]:
        return await reply(msg, f"на вашем балансе нет столько денег! 😒")
    mult = pick([0.25,0.75,0.5,0.5,0.5,0.5,0.5,0.5,0.75,0.75,0.25,1,1,1,1,0.5,0.5,0.5,0.5,1,1,1,1,2,2])
    new_bal = user["balance"] - val + int(val * mult)
    await db.update_user(user["id"], balance=new_bal)
    if mult == 1:
        await record_quest(user["id"], 3, success=False)
        await reply(msg, f"ваши деньги остаются при вас 😯 (x{mult})\n💰 Баланс: {sp(new_bal)}$")
    elif mult < 1:
        await record_quest(user["id"], 3, success=False)
        await reply(msg, f"вы проиграли {sp(val - int(val*mult))}$ 😒 (x{mult})\n💰 Баланс: {sp(new_bal)}$")
    else:
        await record_quest(user["id"], 3)
        await reply(msg, f"вы выиграли {sp(int(val*mult) - val)}$ 😯 (x{mult})\n💰 Баланс: {sp(new_bal)}$")

@dp.message(COMMAND_TEXT == "краш")
async def cmd_crash_help(msg: Message, user):
    await reply(
        msg,
        '🎲 краш рулетка: "Краш [коэффициент] [ставка]". '
        "Например: «Краш 1.20 10к». Коэффициент: от 1.01 до 10."
    )

def _crash_frame(crash_at: float, win: bool, target: float,
                 progress: float = 1.0, final: bool = False):
    """Один кадр графика краш-игры. progress 0..1 — сколько кривой нарисовано."""
    from PIL import Image, ImageDraw, ImageFont

    width, height = 640, 400
    bg = (14, 22, 26)
    green = (46, 231, 138)
    grid_color = (40, 60, 68)
    white = (228, 238, 242)
    red = (235, 87, 87)

    image = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(image)

    left, top, right, bottom = 60, 34, width - 44, height - 52
    plot_w, plot_h = right - left, bottom - top

    def font(size, bold=False):
        try:
            name = "arialbd.ttf" if bold else "arial.ttf"
            return ImageFont.truetype(name, size)
        except Exception:
            return ImageFont.load_default()

    f_axis = font(13)
    f_big = font(52, bold=True)
    f_small = font(15, bold=True)

    def y_for(mult):
        frac = (mult - 1.0) / 9.0
        return bottom - frac * plot_h

    for mult in (1, 2, 4, 6, 8, 10):
        y = y_for(mult)
        draw.line([(left, y), (right, y)], fill=grid_color, width=1)
        draw.text((left - 10, y - 8), f"{mult}x", font=f_axis, fill=(140, 160, 168), anchor="ra")

    for t in (0, 10, 20, 30, 40, 50):
        x = left + plot_w * t / 50
        draw.line([(x, bottom), (x, bottom + 5)], fill=grid_color, width=2)
        draw.text((x, bottom + 10), f"{t}s", font=f_axis, fill=(140, 160, 168), anchor="ma")

    draw.line([(left, bottom), (right, bottom)], fill=(70, 95, 105), width=2)
    draw.line([(left, top), (left, bottom)], fill=(70, 95, 105), width=2)

    steps = 200
    upto = max(1, int(steps * progress))
    points = []
    for i in range(upto + 1):
        frac_t = i / steps
        mult = 1.0 + (crash_at - 1.0) * (frac_t ** 2.2)
        x = left + plot_w * frac_t
        points.append((x, y_for(mult)))

    fill_color = green if win else red
    poly = points + [(points[-1][0], bottom), (points[0][0], bottom)]
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.polygon(poly, fill=fill_color + (60,))
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(image)

    draw.line(points, fill=fill_color, width=4, joint="curve")

    ex, ey = points[-1]
    draw.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill=fill_color)

    if final:
        draw.ellipse([ex - 13, ey - 13, ex + 13, ey + 13], outline=fill_color, width=3)
        draw.ellipse([ex - 21, ey - 21, ex + 21, ey + 21], outline=fill_color, width=1)

    # коэффициент по центру: текущий множитель на конце кривой
    tip_mult = 1.0 + (crash_at - 1.0) * (progress ** 2.2)
    label = f"{tip_mult:.2f}x"
    tw = draw.textlength(label, font=f_big)
    cx, cy = (left + right) / 2, (top + bottom) / 2 - 40
    draw.text((cx - tw / 2 + 3, cy + 3), label, font=f_big, fill=(0, 0, 0))
    draw.text((cx - tw / 2, cy), label, font=f_big, fill=fill_color)

    if target > 1.01:
        draw.text((right - 8, top + 6), f"цель {target:.2f}x", font=f_small,
                  fill=white, anchor="ra")

    return image


def render_crash_gif(crash_at: float, win: bool, target: float,
                     frames: int = 28, duration: int = 55, hold: int = 2000):
    """Собрать анимированный GIF краша и вернуть байты.

    Последний кадр с коэффициентом краша задерживается на hold миллисекунд.
    """
    import io
    from PIL import Image

    images = [
        _crash_frame(crash_at, win, target, progress=(i + 1) / frames,
                     final=(i == frames - 1))
        for i in range(frames)
    ]
    durations = [duration] * (frames - 1) + [hold]
    out = io.BytesIO()
    images[0].save(
        out,
        format="GIF",
        save_all=True,
        append_images=images[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    out.seek(0)
    return out


@dp.message(COMMAND_TEXT.regexp(r"^краш\s+(\d+(?:\.\d+)?)\s+(.+)$"))
async def cmd_crash(msg: Message, user):
    parts = msg.text.split(maxsplit=2)
    target = float(parts[1])
    amount = parse_money(parts[2], user["balance"])
    if target < 1.01 or target > 10:
        return await reply(msg, "укажите коэффициент от 1.01 до 10. 📉")
    if amount is None:
        return await reply(msg, "укажите корректную ставку. ❌")
    if amount > user["balance"]:
        return await reply(msg, "у вас недостаточно денег для этой ставки. ❌")
    crash_at = max(1.0, min(10.0, random.expovariate(1.2) + 1))
    win = crash_at >= target
    if win:
        profit = int(amount * (target - 1))
        new_balance = user["balance"] + profit
        await db.update_user(user["id"], balance=new_balance)
        caption = (
            f"вы выиграли {sp(profit)}$ с коэффициентом {target:.2f}x\n"
            f"📈 На графике выпал коэффициент {crash_at:.2f}x"
        )
    else:
        new_balance = user["balance"] - amount
        await db.update_user(user["id"], balance=new_balance)
        caption = (
            f"вы проиграли {sp(amount)}$ ❌\n"
            f"📉 На графике выпал коэффициент {crash_at:.2f}x"
        )
    gif = render_crash_gif(crash_at, win, target)
    await msg.reply_animation(
        animation=BufferedInputFile(gif.getvalue(), filename="crash.gif"),
        caption=caption,
    )

@dp.message(COMMAND_TEXT.regexp(r"^трейд\s+(вверх|вниз)\s+(.+)$"))
async def cmd_trade(msg: Message, user):
    parts = msg.text.split()
    direction = parts[1].lower()
    val = parse_money(parts[2], user["balance"])
    if val is None: return
    if val > user["balance"]:
        return await reply(msg, "у Вас недостаточно денег 😒")
    if val < 50:
        return await reply(msg, "ставка должна быть больше 50$ 😒")
    rand = random.randint(0, 1)
    nav = 1 if direction == "вверх" else 2
    new_bal = user["balance"] - val
    if rand == nav - 1:
        mult = pick([0.75,0.80,0.90,0.95,1.25,1.5,1.75,2,2.5])
        new_bal += int(val * mult)
        await db.update_user(user["id"], balance=new_bal)
        await record_quest(user["id"], 1)
        await reply(msg, f"курс {'подорожал⤴' if nav==1 else 'подешевел⤵'} на {random.randint(0,100)}$\n✅ Вы заработали +{sp(int(val*mult))}$\n💰 Баланс: {sp(new_bal)}$")
    else:
        await db.update_user(user["id"], balance=new_bal)
        await record_quest(user["id"], 1, success=False)
        await reply(msg, f"курс {'подешевел⤵' if nav==1 else 'подорожал⤴'} на {random.randint(0,100)}$\n❌ Вы потеряли {sp(val)}$\n💰 Баланс: {sp(new_bal)}$")

@dp.message(COMMAND_TEXT.regexp(r"^стаканчик\s+([1-3])\s+(.+)$"))
async def cmd_cups(msg: Message, user):
    parts = msg.text.split()
    choice = int(parts[1])
    val = parse_money(parts[2], user["balance"])
    if val is None: return
    if val > user["balance"]:
        return await reply(msg, f"у Вас недостаточно денег 😔\n💰 Баланс: {sp(user['balance'])}$")
    cup = random.randint(1, 3)
    mult = pick([1.8,2.0,2.2,2.5])
    if cup == choice:
        new_bal = user["balance"] - val + int(val * mult)
        await db.update_user(user["id"], balance=new_bal)
        await record_quest(user["id"], 2)
        await reply(msg, f"вы угадали! Приз {sp(int(val*mult))}$ 😯")
    else:
        new_bal = user["balance"] - val
        await db.update_user(user["id"], balance=new_bal)
        await record_quest(user["id"], 2, success=False)
        await reply(msg, f"вы не угадали, это был {cup}-ый стаканчик 😒")

@dp.message(COMMAND_TEXT.regexp(r"^сейф\s+(\d+)$"))
async def cmd_safe(msg: Message, user):
    if db.timer_active(user, "timers_safe"):
        return await reply(msg, "подожди немного перед следующей попыткой. ⏳")
    n = int(msg.text.split()[1])
    if n < 10 or n >= 100: return
    await db.set_timer(user["id"], "timers_safe", 1800)
    r = random.randint(10, 99)
    if r == n:
        await db.update_user(user["id"], balance=user["balance"]+10000000000)
        return await reply(msg, "невероятно! Вы угадали число.\n💲 Начислено 10.000.000.000$")
    await reply(msg, f"вы не угадали. Выпало \"{r}\"\n🎉 Если угадаете код, получите 10.000.000.000$")

@dp.message(COMMAND_TEXT == "курс")
async def cmd_rate(msg: Message, user):
    await reply(msg, f"курс валют на данный момент:\n💸Биткоин: {sp(BTC)}$")

@dp.message(COMMAND_TEXT.regexp(r"^биткоин\s+(.+)$"))
async def cmd_buy_btc(msg: Message, user):
    n = parse_money(msg.text.split()[1])
    if n is None: return
    total = n * BTC
    if total > user["balance"]:
        return await reply(msg, f"недостаточно денег 😒\nКурс биткоина: {BTC}$")
    await db.update_user(user["id"], balance=user["balance"]-total, btc=user["btc"]+n)
    await reply(msg, f"вы купили {sp(n)}₿ за {sp(total)}$ 💽")

@dp.message(COMMAND_TEXT == "топ")
async def cmd_top(msg: Message, user):
    users = await db.get_all_users()
    top = sorted(users, key=lambda x: x["rating"], reverse=True)[:10]
    lines = []
    for i, u in enumerate(top):
        medal = "🔟" if i == 9 else f"{i+1}."
        lines.append(f"{medal} {u['tag']} — 👑{sp(u['rating'])} | ${rn(u['balance'])}")
    my_rank = next((i+1 for i, u in enumerate(sorted(users, key=lambda x: x["rating"], reverse=True)) if u["id"] == user["id"]), "?")
    text = "топ игроков:\n" + "\n".join(lines) + f"\n—————————————————\n{my_rank}. {user['tag']} — 👑{sp(user['rating'])} | ${rn(user['balance'])}"
    await reply(msg, text, user=user)

@dp.message(COMMAND_TEXT.in_({"топ деньги", "топ по деньгам", "топ баланс"}))
async def cmd_top_money(msg: Message, user):
    users = await db.get_all_users()
    ordered = sorted(users, key=lambda x: x["balance"], reverse=True)
    top = ordered[:10]
    lines = []
    for i, u in enumerate(top):
        medal = "🔟" if i == 9 else f"{i+1}."
        lines.append(f"{medal} {u['tag']} — ${sp(u['balance'])}")
    my_rank = next((i+1 for i, u in enumerate(ordered) if u["id"] == user["id"]), "?")
    text = "💰 топ игроков по деньгам:\n" + "\n".join(lines) + f"\n—————————————————\n{my_rank}. {user['tag']} — ${sp(user['balance'])}"
    await reply(msg, text, user=user)

# ----- бонус -----
@dp.message(COMMAND_TEXT.in_({"бонус", "🔑 бонус"}))
async def cmd_bonus(msg: Message, user):
    if db.timer_active(user, "timers_bonus"):
        return await reply(msg, "бонус можно получить раз в 24 часа 😒")
    prize = random.randint(1, 12)
    updates = {}
    if prize == 1:
        updates["balance"] = user["balance"] + 50000; txt = "вы выиграли 50.000$ 😯"
    elif prize == 2:
        updates["btc"] = user["btc"] + 1000; txt = "вы выиграли 1.000₿ 😯"
    elif prize == 3:
        updates["rating"] = user["rating"] + 5; txt = "вы выиграли 5👑"
    elif prize == 4:
        updates["rating"] = user["rating"] + 1; txt = "вы выиграли 1👑"
    elif prize == 5:
        updates["rating"] = user["rating"] + 10; txt = "вы выиграли 10👑"
    elif prize == 6:
        updates["rating"] = user["rating"] + 2; txt = "вы выиграли 2👑"
    elif prize == 7:
        updates["rating"] = user["rating"] + 3; txt = "вы выиграли 3👑"
    elif prize == 8:
        updates["rating"] = user["rating"] + 4; txt = "вы выиграли 4👑"
    elif prize == 9:
        updates["bank"] = user["bank"] + 1000000; txt = "вы выиграли 1.000.000$ на банковский счёт 😯"
    elif prize == 10:
        updates["bank"] = user["bank"] + 5000000; txt = "вы выиграли 5.000.000$ на банковский счёт 😯"
    elif prize == 11:
        updates["bank"] = user["bank"] + 10000000; txt = "вы выиграли 10.000.000$ на банковский счёт 😯"
    else:
        updates["bank"] = user["bank"] + 50000000; txt = "вы выиграли 50.000.000$ на банковский счёт 😯"
    await db.update_user(user["id"], **updates)
    await db.set_timer(user["id"], "timers_bonus", 86400)
    path_notice = await record_newbie_step(user["id"], 2)
    await reply(msg, txt + (f"\n\n{path_notice}" if path_notice else ""))

# ----- брак -----
@dp.message(COMMAND_TEXT.regexp(r"^брак\s+(\d+)$"))
async def cmd_marry(msg: Message, user):
    if user["marriage_partner"]:
        return await reply(msg, "вы уже в браке. 😒")
    uid = int(msg.text.split()[1])
    if uid == user["uid"]:
        return await reply(msg, "вы не можете жениться на себя. 😒")
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    if target["marriage_partner"]:
        return await reply(msg, "этот человек уже состоит в браке. 😒")
    import json
    reqs = json.loads(target["marriage_requests"] or "[]")
    if user["uid"] in reqs:
        my_reqs = json.loads(user["marriage_requests"] or "[]")
        if target["uid"] in my_reqs:
            await db.update_user(user["id"], marriage_partner=target["uid"], marriage_requests="[]")
            await db.update_user(target["id"], marriage_partner=user["uid"], marriage_requests="[]")
            return await reply(msg, f"вы вступили в брак с \"{target['tag']}\" 💍")
    reqs.append(user["uid"])
    await db.update_user(target["id"], marriage_requests=json.dumps(reqs))
    await reply(msg, f"вы сделали предложение игроку \"{target['tag']}\" 💌")

@dp.message(COMMAND_TEXT == "браки")
async def cmd_marriages(msg: Message, user):
    if user["marriage_partner"]:
        return await reply(msg, "вы уже состоите в браке. 😒")
    import json
    reqs = json.loads(user["marriage_requests"] or "[]")
    if not reqs:
        return await reply(msg, "у вас нет предложений. 😒")
    lines = []
    for uid in reqs:
        u = await db.get_user_by_uid(uid)
        if u: lines.append(f"от \"{u['tag']}\" (ID: {uid})")
    await reply(msg, "💌 предложения:\n" + "\n".join(lines))

@dp.message(COMMAND_TEXT == "развод")
async def cmd_divorce(msg: Message, user):
    if not user["marriage_partner"]:
        return await reply(msg, "вы не состоите в браке. 😒")
    partner = await db.get_user_by_uid(user["marriage_partner"])
    await db.update_user(user["id"], marriage_partner=0)
    if partner:
        await db.update_user(partner["id"], marriage_partner=0)
    await reply(msg, "вы теперь свободный человек 💔")

@dp.message(COMMAND_TEXT.regexp(r"^дата\s+(\d+)$"))
async def cmd_date(msg: Message, user):
    uid = int(msg.text.split()[1])
    u = await db.get_user_by_uid(uid)
    if not u:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await reply(msg, f"📅 дата регистрации {u['tag']}: {u['regDate']}")

@dp.message(COMMAND_TEXT.regexp(r"^(репорт|реп|rep|жалоба)\s+(.+)$"))
async def cmd_report(msg: Message, user):
    try:
        await bot.send_message(OWNER_ID, f"Player id: {user['uid']}\n{msg.text}")
        await reply(msg, "ваше сообщение отправлено. 📩")
    except (TelegramBadRequest, TelegramForbiddenError):
        await reply(msg, "не удалось отправить. ⚠")

@dp.message(COMMAND_TEXT.regexp(r"^ответ\s+(\d+)\s+(.+)$"))
async def cmd_answer(msg: Message, user):
    if user["settings_adm"] < 1:
        return await reply(msg, "команда доступна только администраторам. 🔒")
    _, uid, text = msg.text.split(maxsplit=2)
    target = await db.get_user_by_uid(int(uid))
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    delivered = await notify_user(
        target, f"✉ Сообщение от администратора:\n\n{text}"
    )
    if delivered:
        await reply(msg, "сообщение отправлено. ✅")
    else:
        await reply(msg, "не удалось отправить сообщение пользователю. ⚠")

@dp.message(COMMAND_TEXT.regexp(r"^реши\s+(\d+)\s*([+\-*/])\s*(\d+)$"))
async def cmd_calc(msg: Message, user):
    import re
    m = re.match(r"^реши\s+(\d+)\s*([+\-*/])\s*(\d+)$", msg.text)
    a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
    res = {"+": a+b, "-": a-b, "*": a*b, "/": a/b if b else "деление на 0"}[op]
    await reply(msg, f"🧮 {a} {op} {b} = {res}")

@dp.message(COMMAND_TEXT == "копать")
async def cmd_dig_info(msg: Message, user):
    await reply(msg, "использование: «копать железо/золото/алмазы» 😒")

async def _spend_energy(user):
    """Apply time-based regen, then spend 1 energy. Returns (energy, updates) or None if tired."""
    updates = db.regen_energy(user)
    energy = updates.get("energy", user["energy"])
    if energy < 1:
        if updates:
            await db.update_user(user["id"], **updates)
        return None
    new_energy = energy - 1
    updates["energy"] = new_energy
    updates["last_energy_at"] = time.time() if new_energy < db.ENERGY_MAX else 0
    return new_energy, updates

@dp.message(COMMAND_TEXT == "копать железо")
async def cmd_dig_iron(msg: Message, user):
    spent = await _spend_energy(user)
    if spent is None:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    e, updates = spent
    got = random.randint(16, 97)
    await db.update_user(user["id"], **updates, opit=user["opit"]+1, zhelezo=user["zhelezo"]+got)
    await record_quest(user["id"], 10, amount=user["opit"] + 1, absolute=True)
    path_notice = await record_newbie_step(user["id"], 5)
    if e > 0:
        await reply(
            msg,
            f"+{got} железа.\n💡 Энергия: {e}, опыт: {user['opit']+1}"
            + (f"\n\n{path_notice}" if path_notice else ""),
        )
    else:
        await reply(
            msg,
            f"+{got} железа.\nЭнергия закончилась. ⚠"
            + (f"\n\n{path_notice}" if path_notice else ""),
        )

@dp.message(COMMAND_TEXT == "копать золото")
async def cmd_dig_gold(msg: Message, user):
    if user["opit"] < 300:
        return await reply(msg, "чтобы копать золото нужно больше 300 опыта. ⚠")
    spent = await _spend_energy(user)
    if spent is None:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    e, updates = spent
    got = random.randint(5, 35)
    await db.update_user(user["id"], **updates, opit=user["opit"]+5, zoloto=user["zoloto"]+got)
    await record_quest(user["id"], 10, amount=user["opit"] + 5, absolute=True)
    if e > 0:
        await reply(msg, f"+{got} золота.\n💡 Энергия: {e}, опыт: {user['opit']+5}")
    else:
        await reply(msg, f"+{got} золота.\nЭнергия закончилась. ⚠")

@dp.message(COMMAND_TEXT == "копать алмазы")
async def cmd_dig_diamond(msg: Message, user):
    if user["opit"] < 3000:
        return await reply(msg, "чтобы копать алмазы нужно больше 3000 опыта. ⚠")
    spent = await _spend_energy(user)
    if spent is None:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    e, updates = spent
    got = random.randint(3, 26)
    await db.update_user(user["id"], **updates, opit=user["opit"]+10, almaz=user["almaz"]+got)
    await record_quest(user["id"], 10, amount=user["opit"] + 10, absolute=True)
    if e > 0:
        await reply(msg, f"+{got} алмазов.\n💡 Энергия: {e}, опыт: {user['opit']+10}")
    else:
        await reply(msg, f"+{got} алмазов.\nЭнергия закончилась. ⚠")

@dp.message(COMMAND_TEXT == "железо")
async def cmd_iron(msg: Message, user):
    await reply(msg, f"у вас {sp(user['zhelezo'])} железа. 🎛")

@dp.message(COMMAND_TEXT == "опыт")
async def cmd_exp(msg: Message, user):
    await reply(msg, f"у вас {sp(user['opit'])} опыта. 🏆")

@dp.message(COMMAND_TEXT == "алмазы")
async def cmd_diamonds(msg: Message, user):
    await reply(msg, f"у вас {sp(user['almaz'])} алмазов. 💎")

@dp.message(COMMAND_TEXT == "золото")
async def cmd_gold(msg: Message, user):
    await reply(msg, f"у вас {sp(user['zoloto'])} золота. 🏵")

@dp.message(COMMAND_TEXT == "таксовать")
async def cmd_taxi(msg: Message, user):
    if user["opit"] < 3000:
        return await reply(msg, "чтобы таксовать, нужно 3 000 опыта. Копайте и увеличивайте свой опыт! ⚠")
    spent = await _spend_energy(user)
    if spent is None:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    energy, updates = spent
    earned = random.randint(987923, 3416011)
    await db.update_user(user["id"], **updates, balance=user["balance"] + earned)
    text = f"вы заработали {sp(earned)}$"
    if energy < 1:
        text += "\nЭнергия закончилась. ⚠"
    await reply(msg, text)

@dp.message(COMMAND_TEXT.in_({"взломать", "взлом"}))
async def cmd_hack_game(msg: Message, user):
    if db.timer_active(user, "timers_hack"):
        return await reply(msg, "вы сможете попробовать снова через 5 минут 😒")
    if random.randint(1, 2) == 1:
        earned = random.randint(156781, 451981)
        text = f"вы сообщили об уязвимости и получили награду! ✅ Вы заработали {sp(earned)}$"
    else:
        earned = random.randint(26981051, 41184185)
        text = f"вам удалось ограбить банк в игре! ✅ Вы заработали {sp(earned)}$"
    await db.update_user(user["id"], balance=user["balance"] + earned)
    await db.set_timer(user["id"], "timers_hack", 300)
    await reply(msg, text)

# ----- админ -----
def _admin_panel_text(level, users, auction_enabled, is_owner=False):
    banned = sum(1 for player in users if player["ban"])
    admins = sum(1 for player in users if player["settings_adm"] > 0)
    total_balance = sum(player["balance"] for player in users)
    role = {1: "поддержка", 2: "модератор", 3: "старший администратор", 4: "владелец"}
    auction_status = "включён ✅" if auction_enabled else "выключен ⛔"
    role_name = "владелец" if is_owner else role.get(level, "администратор")
    return (
        f"🛡 Панель администратора\n"
        f"Уровень: {level}/4 ({role_name})\n\n"
        f"👥 Игроков: {sp(len(users))}\n"
        f"⛔ Заблокировано: {sp(banned)}\n"
        f"🔑 Администраторов: {sp(admins)}\n"
        f"💰 Денег на руках у игроков: {sp(total_balance)}$\n"
        f"🔨 Аукцион одежды: {auction_status}\n\n"
        "Команды: «Помощь админ»"
    )


def _admin_panel_keyboard(telegram_id, auction_enabled):
    rows = []
    if telegram_id == OWNER_ID:
        button_text = (
            "⛔ Выключить аукцион"
            if auction_enabled
            else "✅ Включить аукцион"
        )
        rows.append(
            [
                InlineKeyboardButton(
                    text=button_text,
                    callback_data="admin:auction_toggle",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(
                text="🧭 Открыть меню",
                callback_data="menu:home",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


@dp.message(COMMAND_TEXT == "админка")
async def cmd_admin_panel(msg: Message, user):
    level = user["settings_adm"]
    if level < 1 and msg.from_user.id != OWNER_ID:
        return await reply(msg, "панель доступна только администраторам. 🔒")
    users = await db.get_all_users()
    settings = await db.get_settings()
    auction_enabled = bool(settings.get("auction_enabled", False))
    text = _admin_panel_text(
        level, users, auction_enabled, msg.from_user.id == OWNER_ID
    )
    await reply(
        msg,
        text,
        _admin_panel_keyboard(msg.from_user.id, auction_enabled),
    )


@dp.callback_query(F.data == "admin:auction_toggle")
async def cmd_admin_toggle_auction(callback: CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        return await callback.answer(
            "управлять аукционом может только владелец бота. 🔒",
            show_alert=True,
        )
    if not isinstance(callback.message, Message):
        return await callback.answer("Панель больше недоступна.", show_alert=True)
    user = await db.get_user(callback.from_user.id)
    if not user:
        return await callback.answer("Сначала отправь /start.", show_alert=True)

    settings = await db.get_settings()
    auction_enabled = not bool(settings.get("auction_enabled", False))
    await db.set_setting("auction_enabled", auction_enabled)
    await cancel_active_auction()
    users = await db.get_all_users()
    await callback.message.edit_text(
        _admin_panel_text(
            user["settings_adm"], users, auction_enabled, is_owner=True
        ),
        reply_markup=_admin_panel_keyboard(callback.from_user.id, auction_enabled),
    )
    await callback.answer(
        "аукцион включён." if auction_enabled else "аукцион выключен."
    )

@dp.message(COMMAND_TEXT.regexp(r"^игрок\s+(\d+)$"))
async def cmd_admin_player(msg: Message, user):
    if user["settings_adm"] < 1:
        return await reply(msg, "команда доступна только администраторам. 🔒")
    uid = int(msg.text.split()[1])
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "игрок с таким ID не найден. 😒")
    state = "заблокирован ⛔" if target["ban"] else "активен ✅"
    tag = html_escape(str(target["tag"]))
    await reply(
        msg,
        f"👤 Игрок: {tag}\n"
        f"🆔 Игровой ID: {target['uid']}\n"
        f"📨 Telegram ID: {target['id']}\n"
        f"💰 Баланс: {sp(target['balance'])}$\n"
        f"🏦 Банк: {sp(target['bank'])}$\n"
        f"💠 GB: {sp(target['gb'])}\n"
        f"👑 Рейтинг: {sp(target['rating'])}\n"
        f"🌟 Уровень: {target['level']}\n"
        f"🛡 Уровень прав: {target['settings_adm']}/4\n"
        f"Статус: {state}\n"
        f"📅 Регистрация: {target['regDate']}"
    )

@dp.message(COMMAND_TEXT == "игроки")
async def cmd_admin_players(msg: Message, user):
    if user["settings_adm"] < 1:
        return await reply(msg, "команда доступна только администраторам. 🔒")
    users = sorted(await db.get_all_users(), key=lambda player: player["uid"], reverse=True)
    lines = [
        f"{player['uid']}. {html_escape(str(player['tag']))}"
        f" — {'бан' if player['ban'] else 'активен'}"
        for player in users[:20]
    ]
    await reply(msg, "👥 Последние игроки:\n" + ("\n".join(lines) or "игроков пока нет. 😒"))

@dp.message(COMMAND_TEXT == "банлист")
async def cmd_admin_banlist(msg: Message, user):
    if user["settings_adm"] < 1:
        return await reply(msg, "команда доступна только администраторам. 🔒")
    users = sorted(
        (player for player in await db.get_all_users() if player["ban"]),
        key=lambda player: player["uid"],
        reverse=True,
    )
    lines = [
        f"{player['uid']}. {html_escape(str(player['tag']))}"
        for player in users[:50]
    ]
    await reply(msg, "⛔ Заблокированные игроки:\n" + ("\n".join(lines) or "список пуст. 😯"))

@dp.message(COMMAND_TEXT == "админ")
async def cmd_owner_admin(msg: Message, user):
    if msg.from_user.id != OWNER_ID:
        return await reply(msg, "команда доступна только владельцу бота. 🔒")
    await db.update_user(user["id"], settings_adm=4)
    user["settings_adm"] = 4
    await reply(msg, "вам выдан максимальный уровень прав администратора. ✅")

@dp.message(COMMAND_TEXT.regexp(r"^админ\s+(\d+)\s+(\d+)$"))
async def cmd_set_admin_level(msg: Message, user):
    if msg.from_user.id != OWNER_ID:
        return await reply(msg, "изменять права может только владелец бота. 🔒")
    uid, level = (int(value) for value in msg.text.split()[1:])
    if level < 0 or level > 4:
        return await reply(msg, "уровень прав должен быть от 0 до 4. ⚠")
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "игрок с таким ID не найден. 😒")
    await db.update_user(target["id"], settings_adm=level)
    await reply(
        msg,
        f"уровень прав игрока {html_escape(str(target['tag']))} "
        f"установлен: {level}/4. ✅",
    )

@dp.message(COMMAND_TEXT.regexp(r"^передачи\s+(\d+)\s+(вкл|выкл)$"))
async def cmd_admin_transfers(msg: Message, user):
    if user["settings_adm"] < 4:
        return await reply(msg, "команда доступна только владельцу бота. 🔒")
    uid, mode = msg.text.lower().split()[1:]
    target = await db.get_user_by_uid(int(uid))
    if not target:
        return await reply(msg, "игрок с таким ID не найден. 😒")
    enabled = mode == "вкл"
    await db.update_user(target["id"], settings_trade=int(enabled))
    await reply(
        msg,
        f"переводы для игрока {html_escape(str(target['tag']))} "
        f"{'включены' if enabled else 'запрещены'}. {'✅' if enabled else '🚫'}",
    )

@dp.message(COMMAND_TEXT.regexp(r"^снять\s+(\d+)\s+(.+)$"))
async def cmd_admin_deduct(msg: Message, user):
    if user["settings_adm"] < 2:
        return await reply(msg, "команда доступна администраторам 2-го уровня и выше. 🔒")
    parts = msg.text.split(maxsplit=2)
    uid = int(parts[1])
    amount = parse_money(parts[2])
    if amount is None or amount > (1 << 63) - 1:
        return await reply(msg, "укажите корректную сумму для списания. ⚠")
    new_balance = await db.adjust_balance_by_uid(uid, -amount)
    if new_balance is None:
        return await reply(msg, "игрок с таким ID не найден. 😒")
    if new_balance is False:
        return await reply(msg, "на балансе игрока недостаточно денег. 😒")
    target = await db.get_user_by_uid(uid)
    if target and target["notifications"]:
        await notify_user(target, f"Администратор списал с вашего баланса {sp(amount)}$. 💸")
    await reply(
        msg,
        f"списано {sp(amount)}$ у игрока {html_escape(str(target['tag']))}.\n"
        f"Новый баланс: {sp(new_balance)}$ 💰",
    )

@dp.message(COMMAND_TEXT.regexp(r"^выдать\s+(\d+)\s+(.+)$"))
async def cmd_give(msg: Message, user):
    if user["settings_adm"] < 2:
        return await reply(msg, "команда доступна администраторам 2-го уровня и выше. 🔒")
    parts = msg.text.split(maxsplit=2)
    uid = int(parts[1])
    val = parse_money(parts[2])
    if val is None:
        return await reply(msg, "укажите корректную сумму для выдачи. ⚠")
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await db.update_user(target["id"], balance=target["balance"]+val)
    text = f"вы выдали игроку {html_escape(str(target['tag']))} {sp(val)}$ 💸"
    if target["notifications"] and not await notify_user(
        target,
        f"[УВЕДОМЛЕНИЕ]\nАдминистратор выдал вам {sp(val)}$! 💸",
    ):
        text += "\nУведомление игроку не доставлено. ⚠"
    await reply(msg, text)

@dp.message(COMMAND_TEXT.regexp(r"^бан\s+(\d+)$"))
async def cmd_ban(msg: Message, user):
    if user["settings_adm"] < 2:
        return await reply(msg, "команда доступна администраторам 2-го уровня и выше. 🔒")
    uid = int(msg.text.split()[1])
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await db.update_user(target["id"], ban=1)
    if target["notifications"]:
        await notify_user(target, "Ваш аккаунт был заблокирован. ⛔")
    await reply(msg, f"вы забанили игрока {html_escape(str(target['tag']))}. ⛔")

@dp.message(COMMAND_TEXT.regexp(r"^разбан\s+(\d+)$"))
async def cmd_unban(msg: Message, user):
    if user["settings_adm"] < 2:
        return await reply(msg, "команда доступна администраторам 2-го уровня и выше. 🔒")
    uid = int(msg.text.split()[1])
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await db.update_user(target["id"], ban=0)
    if target["notifications"]:
        await notify_user(target, "Ваш аккаунт был разблокирован. ✅")
    await reply(msg, f"вы разбанили игрока {html_escape(str(target['tag']))}. ✅")

@dp.message(COMMAND_TEXT.in_({"рестарт", "restart"}))
async def cmd_restart(msg: Message, user):
    if user["settings_adm"] < 4:
        return await reply(msg, "команда доступна только владельцу бота. 🔒")
    await reply(msg, "бот уходит в перезагрузку. 🔄")
    import os
    os._exit(0)

@dp.message(COMMAND_TEXT.regexp(r"^рассылка\s+(.+)$"))
async def cmd_broadcast(msg: Message, user):
    if user["settings_adm"] < 4:
        return await reply(msg, "команда доступна только владельцу бота. 🔒")
    text = msg.text.split(" ", 1)[1]
    users = await db.get_all_users()
    sent = 0
    failed = 0
    for u in users:
        try:
            await bot.send_message(u["id"], text)
            sent += 1
        except (TelegramBadRequest, TelegramForbiddenError):
            failed += 1
    await reply(msg, f"рассылка завершена. 📢 Отправлено: {sent}, не доставлено: {failed}.")

@dp.message(COMMAND_TEXT.regexp(r"^промо\s+(\d+)$"))
async def cmd_promo_value(msg: Message, user):
    if user["settings_adm"] < 4:
        return await reply(msg, "команда доступна только владельцу бота. 🔒")
    value = int(msg.text.split()[1])
    PROMO["value"] = value
    await db.set_setting("promo_value", value)
    await reply(msg, f"сумма промокода: {sp(value)}. 🎟")

@dp.message(COMMAND_TEXT.regexp(r"^промо\s+лимит\s+(\d+)$"))
async def cmd_promo_limit(msg: Message, user):
    if user["settings_adm"] < 4:
        return await reply(msg, "команда доступна только владельцу бота. 🔒")
    limit = int(msg.text.split()[2])
    PROMO["limit"] = limit
    await db.set_setting("promo_limit", limit)
    await reply(msg, f"лимит использований промокода: {limit}. 🎟")

@dp.message(COMMAND_TEXT.regexp(r"^промо\s+(вкл|тип\s+\w+)$"))
async def cmd_promo_admin(msg: Message, user):
    if user["settings_adm"] < 4:
        return await reply(msg, "команда доступна только владельцу бота. 🔒")
    command_text = msg.text.lower()
    if "вкл" in command_text:
        PROMO["used"] = 0
        PROMO["enabled"] = True
        await db.set_setting("promo_used", 0)
        await db.set_setting("promo_enabled", True)
        await db.reset_user_promos()
        return await reply(msg, "промокод включен! 😯")
    if "тип btc" in command_text:
        PROMO["type"] = "btc"
        await db.set_setting("promo_type", "btc")
        return await reply(msg, "тип промокода: Bitcoin. 😯")
    if "тип баланс" in command_text:
        PROMO["type"] = "balance"
        await db.set_setting("promo_type", "balance")
        return await reply(msg, "тип промокода: Баланс. 😯")

@dp.message(COMMAND_TEXT == "промо бабки")
async def cmd_promo_get(msg: Message, user):
    if not PROMO["enabled"]:
        return await reply(msg, "промокод не активен 😒")
    if user["promo"]:
        return await reply(msg, "вы уже активировали промокод. 😒")
    if PROMO["used"] >= PROMO["limit"]:
        return await reply(msg, "у промокода закончились использования 📢")
    updates = {"promo": 1}
    if PROMO["type"] == "btc":
        updates["btc"] = user["btc"] + PROMO["value"]
    else:
        updates["balance"] = user["balance"] + PROMO["value"]
    await db.update_user(user["id"], **updates)
    PROMO["used"] += 1
    await db.set_setting("promo_used", PROMO["used"])
    await reply(msg, f"зачислено +{sp(PROMO['value'])}{'฿' if PROMO['type']=='btc' else '$'} ✅\n📢 Осталось {PROMO['limit']-PROMO['used']} использований.")

@dp.message(COMMAND_TEXT == "реф")
@dp.message(COMMAND_TEXT == "реферал")
async def cmd_ref(msg: Message, user):
    users = await db.get_all_users()
    referrals = {}
    for player in users:
        if player["referal"]:
            referrals[player["referal"]] = referrals.get(player["referal"], 0) + 1
    own_count = referrals.get(user["uid"], 0)
    bot_info = await bot.get_me()
    top = sorted(referrals.items(), key=lambda item: item[1], reverse=True)[:10]
    lines = []
    for index, (uid, count) in enumerate(top, 1):
        player = await db.get_user_by_uid(uid)
        if player:
            lines.append(f"{index}. {player['tag']} — {sp(count)} реф.")
    text = (
        f"твоих приглашённых игроков: {sp(own_count)}\n"
        f"твоя ссылка: https://t.me/{bot_info.username}?start=ref_{user['uid']}"
    )
    if lines:
        text += "\n\nтоп игроков по рефералам:\n" + "\n".join(lines)
    await reply(msg, text)

register_system_handlers(dp)

@dp.message(F.text)
async def cmd_unknown(msg: Message, user):
    if msg.chat.type == "private":
        text = "такой команды не существует, отправь «помощь» чтобы узнать мои команды. 😖"
        normalized_text = msg.text.strip().lower().lstrip("/").replace("ё", "е")
        parts = normalized_text.split()
        if parts:
            command = parts[0].strip(".,!?;:")
            usage = COMMAND_USAGE.get(command)
            if usage:
                await reply(
                    msg,
                    f"🤔 мне кажется, вы что-то забыли указать...\n"
                    f"📝 использование: «{usage}».",
                )
                return
            query = parts[0].replace("ё", "е").strip(".,!?;:")
            commands = {
                command.replace("ё", "е"): title
                for command, title in COMMAND_SUGGESTIONS.items()
            }
            matches = get_close_matches(query, commands, n=3, cutoff=0.58)
            suggestions = []
            for match in matches:
                title = commands[match]
                if title not in suggestions:
                    suggestions.append(title)
            if suggestions:
                text += "\n\n🔎 Возможно, ты имел в виду:\n"
                text += "\n".join(f"• {suggestion}" for suggestion in suggestions)
        await reply(msg, text)

# ---------- запуск ----------
BOT_COMMANDS = [
    ("help", "Список всех команд"),
    ("menu", "Открыть меню"),
    ("profile", "Профиль"),
    ("balance", "Баланс"),
    ("bonus", "Ежедневный бонус"),
    ("top", "Топ по рейтингу"),
    ("top_money", "Топ по деньгам"),
    ("shop", "Магазин"),
    ("sell", "Продать предмет"),
    ("work", "Работа"),
    ("transfer", "Передать деньги"),
    ("bank", "Банк"),
    ("casino", "Казино"),
    ("report", "Поддержка"),
    ("referral", "Пригласить друзей"),
    ("donate", "Покупка доната"),
    ("rules", "Правила бота"),
]


async def set_bot_commands():
    """Задать меню команд, которое Telegram показывает при вводе «/»."""
    from aiogram.types import BotCommand

    try:
        await bot.set_my_commands(
            [BotCommand(command=name, description=desc) for name, desc in BOT_COMMANDS]
        )
    except Exception as exc:
        print(f"Не удалось задать меню команд: {exc}")


async def check_token():
    """Проверить токен бота. Вернуть True, если токен валиден."""
    try:
        me = await bot.get_me()
    except TelegramUnauthorizedError:
        print("ОШИБКА: неверный токен бота (BOT_TOKEN в config.py).")
        return False
    except TelegramNetworkError as exc:
        print(f"ОШИБКА: нет связи с Telegram: {exc}")
        return False
    print(f"Токен валиден: @{me.username}")
    return True


async def main():
    if not await check_token():
        return False
    await set_bot_commands()
    await db.init_db()
    settings = await db.get_settings()
    if not settings.get("auction_enabled", False):
        await cancel_active_auction()
    PROMO.update({
        "enabled": settings["promo_enabled"],
        "used": settings["promo_used"],
        "limit": settings["promo_limit"],
        "type": settings["promo_type"],
        "value": settings["promo_value"],
    })
    asyncio.create_task(btc_updater())
    asyncio.create_task(business_income())
    asyncio.create_task(double.run())
    await dp.start_polling(bot)
    print("-------------------------------")
    print("  Бот запущен (Python + aiogram)")
    print("-------------------------------")
    return True

if __name__ == "__main__":
    try:
        started = asyncio.run(main())
    except KeyboardInterrupt:
        started = True
    sys.exit(0 if started else 1)