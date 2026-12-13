import asyncio
import aiohttp
from difflib import get_close_matches
import logging
import random
from datetime import datetime
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from config import BOT_TOKEN, OWNER_ID
from utils import sp, rn, gi, decl, rnd, pick, ROTATE_TEXT
from data import (CARS, YACHTS, AIRPLANES, HELICOPTERS, HOMES, APARTMENTS,
                  PHONES, PETS, PETSUPD, FARMS, BUSINESSES, WORKS)
import database as db

logger = logging.getLogger("luxorbot")

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

BTC = 6000
PROMO = {"enabled": False, "used": 0, "limit": 100, "type": "balance", "value": 1000000}
COMMAND_SUGGESTIONS = {
    "помощь": "Помощь",
    "анекдот": "Анекдот",
    "переверни": "Переверни [фраза]",
    "шар": "Шар [фраза]",
    "инфа": "Инфа [фраза]",
    "шанс": "Шанс [фраза]",
    "вероятность": "Вероятность [фраза]",
    "выбери": "Выбери [вариант] или [вариант]",
    "донат": "Донат",
    "профиль": "Профиль",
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
    "бизнес": "Бизнес",
    "бизнесы": "Бизнесы [номер]",
    "работа": "Работа",
    "работать": "Работать",
    "уволиться": "Уволиться",
    "кубик": "Кубик [1-6]",
    "куб": "Куб [1-6]",
    "казино": "Казино [сумма]",
    "трейд": "Трейд [вверх/вниз] [сумма]",
    "стаканчик": "Стаканчик [1-3] [сумма]",
    "сейф": "Сейф [две цифры]",
    "курс": "Курс",
    "биткоин": "Биткоин [количество]",
    "топ": "Топ",
    "бонус": "Бонус",
    "брак": "Брак [ID]",
    "браки": "Браки",
    "развод": "Развод",
    "дата": "Дата [ID]",
    "репорт": "Репорт [текст]",
    "реп": "Реп [текст]",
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
    "промо": "Промо бабки",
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
        user = await db.create_user(msg.from_user.id, msg.from_user.first_name or "Игрок", reg)
    if msg.from_user.id == OWNER_ID and user["settings_adm"] < 4:
        await db.update_user(user["id"], settings_adm=4)
        user["settings_adm"] = 4
    return user

async def reply(msg: Message, text: str, keyboard=None):
    return await msg.reply(text, reply_markup=keyboard)

async def notify_user(user, text):
    try:
        await bot.send_message(user["id"], text)
    except (TelegramBadRequest, TelegramForbiddenError):
        return False
    return True

def configure_logging():
    handler = RotatingFileHandler(
        "bot.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    ))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

def lower_command_first_char(text):
    if isinstance(text, str) and text:
        return text.lower()
    return text

COMMAND_TEXT = F.text.func(lower_command_first_char)

def main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔑 Бонус"), KeyboardButton(text="📚 Помощь"), KeyboardButton(text="🔋 Ферма")],
        ],
        resize_keyboard=True
    )

# ---------- background tasks ----------
async def btc_updater():
    global BTC
    while True:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get("https://api.cryptonator.com/api/ticker/btc-usd") as r:
                    data = await r.json()
                    if data.get("ticker") and data["ticker"].get("price"):
                        BTC = int(float(data["ticker"]["price"]))
        except Exception:
            pass
        await asyncio.sleep(60)

async def farm_income():
    while True:
        await asyncio.sleep(3600)
        users = await db.get_all_users()
        for u in users:
            if u["misc_farm"]:
                rate = {1: 2, 2: 10, 3: 100}.get(u["misc_farm"], 0)
                add = rate * u["farms"]
                await db.update_user(u["id"], farm_btc=u["farm_btc"] + add)

async def business_income():
    while True:
        await asyncio.sleep(3600)
        users = await db.get_all_users()
        for u in users:
            if u["business"]:
                biz = next((b for b in BUSINESSES if b["id"] == u["business"]), None)
                if biz:
                    await db.update_user(u["id"], biz=u["biz"] + biz["earn"])

# ---------- middleware ----------
@dp.message.middleware()
async def user_middleware(handler, event: Message, data):
    user = await get_or_create(event)
    data["user"] = user
    message_text = event.text or event.caption or f"[{event.content_type}]"
    logger.info(
        "message_received telegram_id=%s database_id=%s game_id=%s "
        "player=%r chat_id=%s text=%r",
        event.from_user.id,
        user["id"],
        user["uid"],
        user["tag"],
        event.chat.id,
        message_text,
    )
    if user["ban"]:
        await event.reply("ваш аккаунт заблокирован ⛔")
        return
    if user["settings_firstmsg"]:
        await event.reply(
            "я вижу ты новенький! Рад познакомиться, отправь «помощь» чтобы узнать мои команды. 📚",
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
@dp.message(COMMAND_TEXT == "помощь")
@dp.message(COMMAND_TEXT == "📚 Помощь")
@dp.message(COMMAND_TEXT.in_({"commands", "cmds", "menu", "начать"}))
@dp.message(Command("start", "help", "помощь", "команды", "меню", ignore_case=True))
async def cmd_help(msg: Message, user):
    text = (
        "мои команды:\n\n"
        "🍀 Развлекательные:\n🙊 Анекдот\n↪ Переверни [фраза]\n🔮 Шар [фраза]\n📊 Инфа [фраза]\n⚖ Выбери [фраза] или [фраза2]\n\n"
        "🚀 Игры:\n🎲 Кубик [1-6]\n🎰 Казино [сумма]\n📈 Трейд [вверх/вниз] [сумма]\n🥛 Стаканчик [1-3] [сумма]\n🔦 Сейф [2 цифры]\n🍂 Копать\n🚕 Таксовать\n💻 Взломать\n🏕 Поход\n\n"
        "👔 Работа - список работ\n🔨 Работать\n❌ Уволиться\n\n"
        "💼 Бизнес:\n📈 Бизнес - статистика\n💵 Бизнес снять\n✅ Бизнес улучшить\n\n"
        "🌽 Питомцы:\n🐒 Питомец\n🐪 Питомец поход\n🌟 Питомец улучшить\n\n"
        "🔥 Полезное:\n📠 Реши [пример]\n📊 Курс\n\n"
        "💡 Разное:\n📒 Профиль\n💲 Баланс\n💰 Банк [сумма/снять сумма]\n👑 Рейтинг\n✒ Ник [ник/вкл/выкл]\n"
        "🛒 Магазин\n➖ Продать [предмет]\n🔋 Ферма\n🤝 Передать [id] [сумма]\n🏆 Топ\n💎 Бонус\n"
        "👪 Брак [id]\n⠀ ⠀Браки\n💔 Развод\n⌚ Дата [id]\n🎁 Донат\n\n"
        "🆘 Репорт [фраза]"
    )
    await msg.reply(text, reply_markup=main_keyboard())

@dp.message(COMMAND_TEXT.regexp(r"^помощь\s+(.+)$"))
async def cmd_help_detail(msg: Message, user):
    topic = msg.text.split(maxsplit=1)[1].lower()
    details = {
        "переверни": 'Команда «Переверни» переворачивает введённый текст.',
        "шар": 'Команда «Шар» случайно отвечает на заданный вопрос.',
        "инфа": 'Команда «Инфа», «Шанс» или «Вероятность» показывает случайный шанс.',
        "выбери": 'Команда «Выбери» выбирает один из двух вариантов.',
        "казино": 'Команда «Казино» случайно меняет размер ставки. Можно поставить «всё».',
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
        "брак": 'Команды «Брак [ID]», «Браки» и «Развод» управляют браком.',
        "дата": 'Команда «Дата [ID]» показывает дату регистрации игрока.',
        "репорт": 'Команда «Репорт [текст]» отправляет сообщение владельцу бота.',
    }
    text = details.get(topic)
    if text:
        await reply(msg, text)

@dp.message(COMMAND_TEXT.regexp(r"^переверни\s(.+)$"))
async def cmd_reverse(msg: Message, user):
    m = msg.text.split(" ", 1)[1]
    out = "".join(ROTATE_TEXT.get(c.lower(), "") for c in m)
    await reply(msg, f'держи: "{out[::-1]}"')

@dp.message(COMMAND_TEXT == "анекдот")
async def cmd_joke(msg: Message, user):
    jokes = [
        "Разговаривают два американца:\n— У этих русских не только душа другая. Они и устроены по-другому.\n— ?\n— Я сам слышал, как один сказал другому: «Одень ты на х@й шапку, а то уши замёрзнут».",
        "Бывает, борешься за что-то, борешься, а потом понимаешь: «А пошло оно всё на х@й!» И жить становится намного проще.",
        "«А это точно поможет?» — недоверчиво спрашивала царевна Несмеяна, поднося к губам какую-то самокрутку.",
    ]
    await reply(msg, f"анекдот:\n\n{pick(jokes)}")

@dp.message(COMMAND_TEXT.regexp(r"^шар\s(.+)$"))
async def cmd_ball(msg: Message, user):
    phrases = ['перспективы не очень хорошие','сейчас нельзя предсказать','пока не ясно','знаки говорят - "Да"',
               'знаки говорят - "Нет"','можешь быть уверен в этом','мой ответ - "нет"','мой ответ - "да"','бесспорно']
    await reply(msg, pick(phrases))

@dp.message(COMMAND_TEXT.regexp(r"^(инфа|шанс|вероятность)\s(.+)$"))
async def cmd_chance(msg: Message, user):
    await reply(msg, f"{pick(['шанс этого','мне кажется около'])} {random.randint(0,100)}%")

@dp.message(COMMAND_TEXT.regexp(r"^выбери\s(.+)\sили\s(.+)$"))
async def cmd_choose(msg: Message, user):
    await reply(msg, pick([f"конечно {random.randint(1,2)} вариант", f"мне кажется, что {random.randint(1,2)} вариант лучше"]))

@dp.message(COMMAND_TEXT == "донат")
async def cmd_donate(msg: Message, user):
    await reply(msg, "узнать список товаров и купить донат в автоматическом режиме можно на нашем сайте: https://www.donationalerts.com/r/teenloff ✅")

@dp.message(COMMAND_TEXT == "профиль")
async def cmd_profile(msg: Message, user):
    text = (
        f"🔎 ID: {user['uid']}\n"
        f"💰 Денег: {sp(user['balance'])}$\n"
        f"💳 В банке: {sp(user['bank'])}$\n"
        f"💽 Биткоинов: {sp(user['btc'])}฿\n"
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
                     user["realty_home"],user["realty_apartment"],user["misc_phone"],user["misc_farm"],user["business"],user["misc_pet"]])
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
        if user["business"]: text += f"⠀{BUSINESSES[user['business']-1]['icon']} {BUSINESSES[user['business']-1]['name']}\n"
    text += f"\n📗 Дата регистрации: {user['regDate']}"
    await reply(msg, f"твой профиль:\n{text}")

@dp.message(COMMAND_TEXT == "баланс")
async def cmd_balance(msg: Message, user):
    text = f"на руках {sp(user['balance'])}$ 💸"
    if user["bank"]: text += f"\n💳 В банке {sp(user['bank'])}$"
    if user["btc"]: text += f"\n💽 Биткоинов {sp(user['btc'])}฿"
    if user["zhelezo"]: text += f"\n🎛 {user['zhelezo']} железа"
    if user["zoloto"]: text += f"\n🏵 {user['zoloto']} золота"
    if user["almaz"]: text += f"\n💎 {user['almaz']} алмаза"
    await reply(msg, text)

@dp.message(COMMAND_TEXT.regexp(r"^банк$"))
async def cmd_bank(msg: Message, user):
    if user["bank"] < 1:
        await reply(msg, "ваш банковский счет пуст.")
    else:
        await reply(msg, f"на балансе в банке {user['bank']}$\n✍🏻 Введите \"Банк [кол-во]\" для пополнения")

@dp.message(COMMAND_TEXT.regexp(r"^банк\s+снять\s+(.+)$"))
async def cmd_bank_withdraw(msg: Message, user):
    val = parse_money(msg.text.lower().split("снять",1)[1].strip(), user["bank"])
    if val is None or val <= 0:
        return
    if val > user["bank"]:
        return await reply(msg, "у вас нет данной суммы")
    await db.update_user(user["id"], balance=user["balance"]+val, bank=user["bank"]-val)
    await reply(msg, f"вы сняли {sp(val)}$\n💳 Остаток: {sp(user['bank']-val)}$\n💰 Баланс: {sp(user['balance']+val)}$")

@dp.message(COMMAND_TEXT.regexp(r"^банк\s+(.+)$"))
async def cmd_bank_deposit(msg: Message, user):
    val = parse_money(msg.text.lower().split("банк",1)[1].strip(), user["balance"])
    if val is None:
        return
    if val > user["balance"]:
        return await reply(msg, "на вашем балансе нет столько денег. 😯")
    await db.update_user(user["id"], balance=user["balance"]-val, bank=user["bank"]+val)
    await reply(msg, f"вы положили в банк {sp(val)}$ 😯\n💰 На руках {sp(user['balance']-val)}$")

@dp.message(COMMAND_TEXT.regexp(r"^передать\s+(\d+)\s+(.+)$"))
async def cmd_transfer(msg: Message, user):
    parts = msg.text.split()
    uid = int(parts[1])
    val = parse_money(parts[2], user["balance"])
    if val is None:
        return
    if not user["settings_trade"]:
        return await reply(msg, "у вас установлен бан передачи 😒")
    if val > user["balance"]:
        return await reply(msg, f"недостаточно денег\n💰 Баланс: {sp(user['balance'])}$")
    target = await db.get_user_by_uid(uid)
    if not target or target["uid"] == user["uid"]:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    if not await db.transfer_balance(user["id"], target["id"], val):
        return await reply(msg, f"недостаточно денег\n💰 Баланс: {sp(user['balance'])}$")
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
        return await reply(msg, "у вас недостаточно денег")
    await db.update_user(user["id"], balance=user["balance"]-cost, rating=user["rating"]+n)
    await reply(msg, f"вы повысили рейтинг на {sp(n)}👑 за {sp(cost)}$")

@dp.message(COMMAND_TEXT.regexp(r"^ник\s+(вкл|выкл)$"))
async def cmd_nick_toggle(msg: Message, user):
    mode = msg.text.split()[1].lower()
    val = 1 if mode == "вкл" else 0
    await db.update_user(user["id"], mention=val)
    await reply(msg, f"гиперссылка {'включена' if val else 'отключена'}!")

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
        "👑 Рейтинг [кол-во] - $250 млн\n💼 Бизнесы\n💽 Биткоин [кол-во]\n\n"
        "🔎 Для покупки используйте \"[категория] [номер]\"."
    )

# ----- продажа -----
@dp.message(COMMAND_TEXT.regexp(r"^продать\s+(.+)$"))
async def cmd_sell(msg: Message, user):
    item = msg.text.split(" ", 1)[1].lower()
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
            cost = int(arr[idx-1]["cost"] * 0.85)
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
            await db.update_user(user["id"], **updates)
            return await reply(msg, f"вы продали за {sp(cost)}$")
    if "рейтинг" in item:
        amount = parse_money(item.replace("рейтинг", "").strip())
        if amount is None or amount > user["rating"]:
            return await reply(msg, "у вас недостаточно рейтинга 😒")
        total = amount * 150000000
        await db.update_user(
            user["id"], balance=user["balance"] + total, rating=user["rating"] - amount
        )
        return await reply(msg, f"вы продали {sp(amount)} рейтинга за {sp(total)}$")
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
        if user["btc"] < 1: return await reply(msg, "недостаточно биткоинов")
        total = BTC * user["btc"]
        await db.update_user(user["id"], balance=user["balance"]+total, btc=0)
        return await reply(msg, f"вы продали {user['btc']}₿ за {sp(total)}$")

# ----- покупка транспорта/недвижимости -----
def make_buy_handler(regex, field, items):
    @dp.message(COMMAND_TEXT.regexp(regex))
    async def handler(msg: Message, user):
        parts = msg.text.split()
        if len(parts) < 2:
            lines = "\n".join(f"{'🔹' if user[field]==i['id'] else '🔸'} {i['id']}. {i['name']} ({sp(i['cost'])}$)" for i in items)
            return await reply(msg, lines + f"\n\nДля покупки введите \"{parts[0]} [номер]\"")
        try:
            num = int(parts[1])
        except:
            return
        item = next((i for i in items if i["id"] == num), None)
        if not item: return
        if user[field]:
            return await reply(msg, f"у вас уже есть ({items[user[field]-1]['name']}), введите \"Продать\"")
        if user["balance"] < item["cost"]:
            return await reply(msg, "недостаточно денег")
        await db.update_user(user["id"], balance=user["balance"]-item["cost"], **{field: item["id"]})
        await reply(msg, f"вы купили \"{item['name']}\" за {sp(item['cost'])}$")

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
        return await reply(msg, f"питомцы:\n{lines}\n\nДля покупки: \"Питомцы [номер]\"")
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
    if user["timers_poxod"]:
        return await reply(msg, "вы сможете отправить питомца в поход через 60 минут. 😒")
    cash = random.randint(736, 2879)
    await db.update_user(user["id"], balance=user["balance"]+cash, timers_poxod=1)
    await reply(msg, f"ваш питомец нашёл в походе {sp(cash)}$. Улучшайте своего питомца! 😯")
    asyncio.create_task(reset_timer(user["id"], "timers_poxod", 3600))

@dp.message(COMMAND_TEXT == "поход")
async def cmd_hike(msg: Message, user):
    if user["timers_poxod2"]:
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
    await db.update_user(
        user["id"], **{field: user[field] + amount, "timers_poxod2": 1}
    )
    await reply(msg, f"находясь в походе, вы нашли {label} 😯")
    asyncio.create_task(reset_timer(user["id"], "timers_poxod2", 86400))

async def reset_timer(user_id, field, seconds):
    await asyncio.sleep(seconds)
    await db.update_user(user_id, **{field: 0})

# ----- фермы -----
@dp.message(COMMAND_TEXT.regexp(r"^фермы(\s\d+)?(\s\d+)?$"))
async def cmd_buy_farm(msg: Message, user):
    parts = msg.text.split()
    if len(parts) < 2:
        lines = "\n".join(f"{'🔹' if user['misc_farm']==f['id'] else '🔸'} {f['id']}. {f['name']} ({sp(f['cost'])}$)" for f in FARMS)
        return await reply(msg, f"Майнинг фермы:\n{lines}\n\nДля покупки: \"Фермы [номер] [кол-во]\"")
    try:
        fid = int(parts[1]); count = int(parts[2]) if len(parts)>2 else 1
    except: return
    farm = next((f for f in FARMS if f["id"]==fid), None)
    if not farm: return
    if count < 1:
        return await reply(msg, "количество ферм должно быть больше нуля")
    if count > user["farmslimit"] - user["farms"]:
        return await reply(msg, "вы достигли лимита ферм. 😒")
    total = farm["cost"] * count
    if user["balance"] < total:
        return await reply(msg, "недостаточно денег 😒")
    await db.update_user(user["id"], balance=user["balance"]-total, misc_farm=fid, farms=user["farms"]+count)
    await reply(msg, f"вы купили {farm['name']} (x{count}) за {sp(total)}$\n💰 Баланс: {sp(user['balance']-total)}$")

@dp.message(COMMAND_TEXT.in_({"ферма", "🔋 Ферма"}))
async def cmd_collect_farm(msg: Message, user):
    if not user["misc_farm"]:
        return await reply(msg, "у Вас нет майнинговых ферм. 😒")
    if not user["farm_btc"]:
        return await reply(msg, "на ваших фермах еще нет биткоинов. Новые биткойны появятся через час 🔎")
    got = user["farm_btc"]
    await db.update_user(user["id"], btc=user["btc"]+got, farm_btc=0)
    await reply(msg, f"вы собрали со своих ферм {sp(got)}฿")

# ----- бизнес -----
@dp.message(COMMAND_TEXT.regexp(r"^бизнесы(\s\d+)?$"))
async def cmd_buy_biz(msg: Message, user):
    parts = msg.text.split()
    if len(parts) < 2:
        lines = "\n".join(f"{'🔸' if user['business']==b['id'] else '🔹'} {b['id']}. {b['name']} - {sp(b['cost'])}$\n⠀ ⠀Прибыль: {sp(b['earn'])}$/час" for b in BUSINESSES)
        return await reply(msg, f"бизнесы:\n{lines}\n\nДля покупки: \"Бизнесы [номер]\"")
    try: num = int(parts[1])
    except: return
    biz = next((b for b in BUSINESSES if b["id"]==num), None)
    if not biz: return
    if user["business"]:
        return await reply(msg, f"у вас уже есть бизнес ({BUSINESSES[user['business']-1]['name']}), введите \"Продать бизнес\"")
    if user["balance"] < biz["cost"]:
        return await reply(msg, "недостаточно денег")
    await db.update_user(user["id"], balance=user["balance"]-biz["cost"], business=biz["id"], bizlvl=1)
    await reply(msg, f"вы купили \"{biz['name']}\" за {sp(biz['cost'])}$")

@dp.message(COMMAND_TEXT == "бизнес")
async def cmd_biz_info(msg: Message, user):
    if not user["business"]:
        return await reply(msg, "у Вас нет бизнеса! 😒\nДля выбора отправьте «Бизнесы»")
    biz = BUSINESSES[user["business"]-1]
    lvlcash = biz["earn"] * user["bizlvl"]
    updprice = int(biz["cost"] * 2) * user["bizlvl"]
    await reply(msg, f"статистика \"{biz['name']}\":\n💸 Прибыль: {sp(lvlcash)}$/час\n💰 На счёте: {sp(user['biz'])}$\n🌟 Уровень: {user['bizlvl']}\n✅ Стоимость улучшения: {sp(updprice)}$")

@dp.message(COMMAND_TEXT == "бизнес улучшить")
async def cmd_biz_upgrade(msg: Message, user):
    if not user["business"]:
        return await reply(msg, "у Вас нет бизнеса! 😒")
    biz = BUSINESSES[user["business"]-1]
    price = int(biz["cost"] * 2) * user["bizlvl"]
    if user["balance"] < price:
        return await reply(msg, "недостаточно денег. 😒")
    await db.update_user(user["id"], balance=user["balance"]-price, bizlvl=user["bizlvl"]+1)
    await reply(msg, f"вы успешно улучшили бизнес. 😯\n💰 Баланс: {sp(user['balance']-price)}$")

@dp.message(COMMAND_TEXT == "бизнес снять")
async def cmd_biz_withdraw(msg: Message, user):
    if not user["business"]:
        return await reply(msg, "у Вас нет бизнеса! 😒")
    if not user["biz"]:
        return await reply(msg, "у вас нет денег на счёте этого бизнеса. 😒")
    amount = user["biz"]
    await db.update_user(user["id"], balance=user["balance"]+amount, biz=0)
    await reply(msg, f"вы сняли со счёта бизнеса {sp(amount)}$ 😯")

# ----- работа -----
@dp.message(COMMAND_TEXT.regexp(r"^работа\s+(\d+)$"))
async def cmd_take_job(msg: Message, user):
    if user["work"]:
        return await reply(msg, f"ваша профессия - {WORKS[user['work']-1]['name']}")
    n = int(msg.text.split()[1])
    work = next((w for w in WORKS if w["id"]==n), None)
    if not work: return
    if work["requiredLevel"] > user["level"]:
        return await reply(msg, "вы не можете устроиться на эту работу!")
    await db.update_user(user["id"], work=work["id"])
    await reply(msg, f"вы устроились работать - {work['name']}\n👔 Введите \"Работать\"")

@dp.message(COMMAND_TEXT == "работа")
async def cmd_jobs(msg: Message, user):
    if user["work"]:
        return await reply(msg, f"ваша профессия - {WORKS[user['work']-1]['name']}")
    lines = "\n".join(f"🔹 {w['id']}. {w['name']} - зарплата ~{sp(w['max'])}$" for w in WORKS)
    await reply(msg, f"профессии:\n{lines}\n\nДля трудоустройства: \"Работа [номер]\"")

@dp.message(COMMAND_TEXT == "работать")
async def cmd_work(msg: Message, user):
    if not user["work"]:
        return await reply(msg, "вы нигде не работаете 😩\nДля трудоустройства введите \"Работа\"")
    if user["timers_hasWorked"]:
        return await reply(msg, "рабочий день закончен.\n⏳ Вы сможете работать через 10 минут")
    work = WORKS[user["work"]-1]
    earn = random.randint(work["min"], work["max"])
    await db.update_user(user["id"], balance=user["balance"]+earn, exp=user["exp"]+1, timers_hasWorked=1)
    await reply(msg, f"рабочий день закончен\n💵 Вы заработали {sp(earn)}$")
    asyncio.create_task(reset_timer(user["id"], "timers_hasWorked", 600))

@dp.message(COMMAND_TEXT == "уволиться")
async def cmd_fire(msg: Message, user):
    if not user["work"]:
        return await reply(msg, "вы нигде не работаете")
    await db.update_user(user["id"], work=0)
    await reply(msg, "вы уволились со своей работы")

# ----- игры -----
@dp.message(COMMAND_TEXT.regexp(r"^(кубик|куб)\s+([1-6])$"))
async def cmd_dice(msg: Message, user):
    n = int(msg.text.split()[1])
    r = random.randint(1, 6)
    if r == n:
        await db.update_user(user["id"], balance=user["balance"]+2000000)
        return await reply(msg, "вы угадали! Приз 2.000.000$")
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
        await reply(msg, f"ваши деньги остаются при вас 😯 (x{mult})\n💰 Баланс: {sp(new_bal)}$")
    elif mult < 1:
        await reply(msg, f"вы проиграли {sp(val - int(val*mult))}$ 😒 (x{mult})\n💰 Баланс: {sp(new_bal)}$")
    else:
        await reply(msg, f"вы выиграли {sp(int(val*mult) - val)}$ 😯 (x{mult})\n💰 Баланс: {sp(new_bal)}$")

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
        await reply(msg, f"курс {'подорожал⤴' if nav==1 else 'подешевел⤵'} на {random.randint(0,100)}$\n✅ Вы заработали +{sp(int(val*mult))}$\n💰 Баланс: {sp(new_bal)}$")
    else:
        await db.update_user(user["id"], balance=new_bal)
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
    mult = pick([0.95,0.90,0.85,0.80,0.75,0.70,0.65])
    if cup == choice:
        new_bal = user["balance"] - val + int(val * mult)
        await db.update_user(user["id"], balance=new_bal)
        await reply(msg, f"вы угадали! Приз {sp(int(val*mult))}$ 😯")
    else:
        new_bal = user["balance"] - val
        await db.update_user(user["id"], balance=new_bal)
        await reply(msg, f"вы не угадали, это был {cup}-ый стаканчик 😒")

@dp.message(COMMAND_TEXT.regexp(r"^сейф\s+(\d+)$"))
async def cmd_safe(msg: Message, user):
    n = int(msg.text.split()[1])
    if n < 10 or n >= 100: return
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
        return await reply(msg, f"недостаточно денег\nКурс биткоина: {BTC}$")
    await db.update_user(user["id"], balance=user["balance"]-total, btc=user["btc"]+n)
    await reply(msg, f"вы купили {sp(n)}₿ за {sp(total)}$")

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
    await reply(msg, text)

# ----- бонус -----
@dp.message(COMMAND_TEXT.in_({"бонус", "🔑 Бонус"}))
async def cmd_bonus(msg: Message, user):
    if user["timers_bonus"]:
        return await reply(msg, "бонус можно получить раз в 24 часа 😒")
    prize = random.randint(1, 12)
    updates = {"timers_bonus": 1}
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
    await reply(msg, txt)
    asyncio.create_task(reset_timer(user["id"], "timers_bonus", 86400))

# ----- брак -----
@dp.message(COMMAND_TEXT.regexp(r"^брак\s+(\d+)$"))
async def cmd_marry(msg: Message, user):
    if user["marriage_partner"]:
        return await reply(msg, "вы уже в браке")
    uid = int(msg.text.split()[1])
    if uid == user["uid"]:
        return await reply(msg, "вы не можете жениться на себя")
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    if target["marriage_partner"]:
        return await reply(msg, "этот человек уже состоит в браке")
    import json
    reqs = json.loads(target["marriage_requests"] or "[]")
    if user["uid"] in reqs:
        my_reqs = json.loads(user["marriage_requests"] or "[]")
        if target["uid"] in my_reqs:
            await db.update_user(user["id"], marriage_partner=target["uid"], marriage_requests="[]")
            await db.update_user(target["id"], marriage_partner=user["uid"], marriage_requests="[]")
            return await reply(msg, f"вы вступили в брак с \"{target['tag']}\"")
    reqs.append(user["uid"])
    await db.update_user(target["id"], marriage_requests=json.dumps(reqs))
    await reply(msg, f"вы сделали предложение игроку \"{target['tag']}\"")

@dp.message(COMMAND_TEXT == "браки")
async def cmd_marriages(msg: Message, user):
    if user["marriage_partner"]:
        return await reply(msg, "вы уже состоите в браке")
    import json
    reqs = json.loads(user["marriage_requests"] or "[]")
    if not reqs:
        return await reply(msg, "у вас нет предложений")
    lines = []
    for uid in reqs:
        u = await db.get_user_by_uid(uid)
        if u: lines.append(f"от \"{u['tag']}\" (ID: {uid})")
    await reply(msg, "предложения:\n" + "\n".join(lines))

@dp.message(COMMAND_TEXT == "развод")
async def cmd_divorce(msg: Message, user):
    if not user["marriage_partner"]:
        return await reply(msg, "вы не состоите в браке")
    partner = await db.get_user_by_uid(user["marriage_partner"])
    await db.update_user(user["id"], marriage_partner=0)
    if partner:
        await db.update_user(partner["id"], marriage_partner=0)
    await reply(msg, "вы теперь свободный человек")

@dp.message(COMMAND_TEXT.regexp(r"^дата\s+(\d+)$"))
async def cmd_date(msg: Message, user):
    uid = int(msg.text.split()[1])
    u = await db.get_user_by_uid(uid)
    if not u:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await reply(msg, f"дата регистрации {u['tag']}: {u['regDate']}")

@dp.message(COMMAND_TEXT.regexp(r"^(репорт|реп|rep|жалоба)\s+(.+)$"))
async def cmd_report(msg: Message, user):
    try:
        await bot.send_message(OWNER_ID, f"Player id: {user['uid']}\n{msg.text}")
        await reply(msg, "ваше сообщение отправлено.")
    except (TelegramBadRequest, TelegramForbiddenError):
        await reply(msg, "не удалось отправить")

@dp.message(COMMAND_TEXT.regexp(r"^ответ\s+(\d+)\s+(.+)$"))
async def cmd_answer(msg: Message, user):
    if user["settings_adm"] < 1:
        return
    _, uid, text = msg.text.split(maxsplit=2)
    target = await db.get_user_by_uid(int(uid))
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    delivered = await notify_user(
        target, f"✉ Сообщение от администратора:\n\n{text}"
    )
    if delivered:
        await reply(msg, "сообщение отправлено.")
    else:
        await reply(msg, "не удалось отправить сообщение пользователю.")

@dp.message(COMMAND_TEXT.regexp(r"^реши\s+(\d+)\s*([+\-*/])\s*(\d+)$"))
async def cmd_calc(msg: Message, user):
    import re
    m = re.match(r"^реши\s+(\d+)\s*([+\-*/])\s*(\d+)$", msg.text)
    a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
    res = {"+": a+b, "-": a-b, "*": a*b, "/": a/b if b else "деление на 0"}[op]
    await reply(msg, f"{a} {op} {b}={res}")

@dp.message(COMMAND_TEXT == "копать")
async def cmd_dig_info(msg: Message, user):
    await reply(msg, "использование: «копать железо/золото/алмазы» 😒")

@dp.message(COMMAND_TEXT == "копать железо")
async def cmd_dig_iron(msg: Message, user):
    if user["energy"] < 1:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    got = random.randint(16, 97)
    e = user["energy"] - 1
    await db.update_user(user["id"], energy=e, opit=user["opit"]+1, zhelezo=user["zhelezo"]+got)
    if e > 0:
        await reply(msg, f"+{got} железа.\n💡 Энергия: {e}, опыт: {user['opit']+1}")
    else:
        await reply(msg, f"+{got} железа.\nЭнергия закончилась. ⚠")
        asyncio.create_task(reset_energy(user["id"]))

@dp.message(COMMAND_TEXT == "копать золото")
async def cmd_dig_gold(msg: Message, user):
    if user["opit"] < 300:
        return await reply(msg, "чтобы копать золото нужно больше 300 опыта. ⚠")
    if user["energy"] < 1:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    got = random.randint(5, 35)
    e = user["energy"] - 1
    await db.update_user(user["id"], energy=e, opit=user["opit"]+5, zoloto=user["zoloto"]+got)
    if e > 0:
        await reply(msg, f"+{got} золота.\n💡 Энергия: {e}, опыт: {user['opit']+5}")
    else:
        await reply(msg, f"+{got} золота.\nЭнергия закончилась. ⚠")
        asyncio.create_task(reset_energy(user["id"]))

@dp.message(COMMAND_TEXT == "копать алмазы")
async def cmd_dig_diamond(msg: Message, user):
    if user["opit"] < 3000:
        return await reply(msg, "чтобы копать алмазы нужно больше 3000 опыта. ⚠")
    if user["energy"] < 1:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    got = random.randint(3, 26)
    e = user["energy"] - 1
    await db.update_user(user["id"], energy=e, opit=user["opit"]+10, almaz=user["almaz"]+got)
    if e > 0:
        await reply(msg, f"+{got} алмазов.\n💡 Энергия: {e}, опыт: {user['opit']+10}")
    else:
        await reply(msg, f"+{got} алмазов.\nЭнергия закончилась. ⚠")
        asyncio.create_task(reset_energy(user["id"]))

async def reset_energy(user_id):
    await asyncio.sleep(300)
    u = await db.get_user(user_id)
    if u and u["energy"] < 10:
        await db.update_user(user_id, energy=10)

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
    if user["energy"] < 1:
        return await reply(msg, "вы сильно устали.\n⚠ Энергия появляется каждые 5 минут!")
    earned = random.randint(987923, 3416011)
    energy = user["energy"] - 1
    await db.update_user(user["id"], balance=user["balance"] + earned, energy=energy)
    text = f"вы заработали {sp(earned)}$"
    if energy < 1:
        text += "\nЭнергия закончилась. ⚠"
        asyncio.create_task(reset_energy(user["id"]))
    await reply(msg, text)

@dp.message(COMMAND_TEXT.in_({"взломать", "взлом"}))
async def cmd_hack_game(msg: Message, user):
    if user["timers_hack"]:
        return await reply(msg, "вы сможете попробовать снова через 5 минут 😒")
    if random.randint(1, 2) == 1:
        earned = random.randint(156781, 451981)
        text = f"вы сообщили об уязвимости и получили награду! ✅ Вы заработали {sp(earned)}$"
    else:
        earned = random.randint(26981051, 41184185)
        text = f"вам удалось ограбить банк в игре! ✅ Вы заработали {sp(earned)}$"
    await db.update_user(user["id"], balance=user["balance"] + earned, timers_hack=1)
    await reply(msg, text)
    asyncio.create_task(reset_timer(user["id"], "timers_hack", 300))

# ----- админ -----
@dp.message(COMMAND_TEXT.regexp(r"^выдать\s+(\d+)\s+(.+)$"))
async def cmd_give(msg: Message, user):
    if user["settings_adm"] < 2: return
    parts = msg.text.split()
    uid = int(parts[1])
    val = parse_money(parts[2])
    if val is None: return
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await db.update_user(target["id"], balance=target["balance"]+val)
    text = f"вы выдали игроку {target['tag']} {sp(val)}$"
    if target["notifications"] and not await notify_user(
        target,
        f"[УВЕДОМЛЕНИЕ]\nАдминистратор выдал вам {sp(val)}$!",
    ):
        text += "\nУведомление игроку не доставлено."
    await reply(msg, text)

@dp.message(COMMAND_TEXT.regexp(r"^бан\s+(\d+)$"))
async def cmd_ban(msg: Message, user):
    if user["settings_adm"] < 2: return
    uid = int(msg.text.split()[1])
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await db.update_user(target["id"], ban=1)
    if target["notifications"]:
        await notify_user(target, "Ваш аккаунт был заблокирован. ⛔")
    await reply(msg, f"вы забанили игрока {target['tag']}.")

@dp.message(COMMAND_TEXT.regexp(r"^разбан\s+(\d+)$"))
async def cmd_unban(msg: Message, user):
    if user["settings_adm"] < 2: return
    uid = int(msg.text.split()[1])
    target = await db.get_user_by_uid(uid)
    if not target:
        return await reply(msg, "укажите ID игрока из его профиля. 😒")
    await db.update_user(target["id"], ban=0)
    if target["notifications"]:
        await notify_user(target, "Ваш аккаунт был разблокирован.")
    await reply(msg, f"вы разбанили игрока {target['tag']}.")

@dp.message(COMMAND_TEXT.in_({"рестарт", "restart"}))
async def cmd_restart(msg: Message, user):
    if user["settings_adm"] < 4: return
    await reply(msg, "бот уходит в перезагрузку.")
    import os
    os._exit(0)

@dp.message(COMMAND_TEXT.regexp(r"^рассылка\s+(.+)$"))
async def cmd_broadcast(msg: Message, user):
    if user["settings_adm"] < 4: return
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
    await reply(msg, f"рассылка завершена. Отправлено: {sent}, не доставлено: {failed}.")

@dp.message(COMMAND_TEXT.regexp(r"^промо\s+(\d+)$"))
async def cmd_promo_value(msg: Message, user):
    if user["settings_adm"] < 4:
        return
    value = int(msg.text.split()[1])
    PROMO["value"] = value
    await db.set_setting("promo_value", value)
    await reply(msg, f"сумма промокода: {sp(value)}. 😯")

@dp.message(COMMAND_TEXT.regexp(r"^промо\s+лимит\s+(\d+)$"))
async def cmd_promo_limit(msg: Message, user):
    if user["settings_adm"] < 4:
        return
    limit = int(msg.text.split()[2])
    PROMO["limit"] = limit
    await db.set_setting("promo_limit", limit)
    await reply(msg, f"лимит использований промокода: {limit}. 😯")

@dp.message(COMMAND_TEXT.regexp(r"^промо\s+(вкл|тип\s+\w+)$"))
async def cmd_promo_admin(msg: Message, user):
    if user["settings_adm"] < 4: return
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
    await reply(msg, "акция завершена. 🙅")

@dp.message(F.text)
async def cmd_unknown(msg: Message, user):
    if msg.chat.type == "private":
        text = "такой команды не существует, отправь «помощь» чтобы узнать мои команды. 😖"
        parts = msg.text.strip().lower().lstrip("/").split()
        if parts:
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
async def main():
    configure_logging()
    await db.init_db()
    settings = await db.get_settings()
    PROMO.update({
        "enabled": settings["promo_enabled"],
        "used": settings["promo_used"],
        "limit": settings["promo_limit"],
        "type": settings["promo_type"],
        "value": settings["promo_value"],
    })
    asyncio.create_task(btc_updater())
    asyncio.create_task(farm_income())
    asyncio.create_task(business_income())
    print("-------------------------------")
    print("  Бот запущен (Python + aiogram)")
    print("-------------------------------")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())