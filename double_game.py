import asyncio
import base64
import hashlib
import io
import secrets
import time
from dataclasses import dataclass
from datetime import datetime
from html import escape

from aiogram import F
from aiogram.exceptions import TelegramAPIError
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

DOUBLE_CHAT_ID = -1005676823421
ROUND_SECONDS = 60
MIN_BET = 10
BET_MULTIPLIERS = (2, 3, 5, 10, 50)
MULT_COLORS = {2: "🔵", 3: "🟡", 5: "🔴", 10: "🟢", 50: "🟤"}
MULT_RGB = {
    2: (96, 165, 250),
    3: (246, 211, 75),
    5: (235, 87, 87),
    10: (46, 231, 138),
    50: (45, 130, 133),
}
KEYCAPS = {
    "0": "0⃣", "1": "1⃣", "2": "2⃣", "3": "3⃣", "4": "4⃣",
    "5": "5⃣", "6": "6⃣", "7": "7⃣", "8": "8⃣", "9": "9⃣",
    "10": "🔟",
}

DOUBLE_HELP_TEXT = (
    "🔰 <b>Помощь по игре в Double</b>\n"
    "\n"
    "<b>Double.</b>\n"
    "Выбери множитель, поставь GB и дождись результата. Совпал твой множитель — "
    "получаешь выплату. Выпал другой — ставка проигрывает.\n"
    "\n"
    "×2 · ×3 · ×5 · ×10 · ×50\n"
    "Один раунд. Пять множителей.\n"
    "\n"
    "🎮 <b>Как играть</b>\n"
    "\n"
    "<b>01. Отправь множитель и сумму</b>\n"
    "Например, <code>2 1000</code> — это ставка 1 000 GB на ×2. Команду нужно "
    "отправить в беседу Double.\n"
    "\n"
    "<b>02. Дождись результата раунда</b>\n"
    "Бот объявит выпавший множитель и начислит выигрыш. Раунд длится около минуты "
    "с первой ставки.\n"
    "\n"
    "Не успел поставить? В последние секунды приём закрывается. Дождись следующего "
    "раунда. Оставшееся время покажет команда «банк».\n"
    "\n"
    "📌 <b>Команды под рукой</b>\n"
    "◷ <code>банк</code> — ставки и время до конца раунда\n"
    "⧉ <code>GB</code> · <code>баланс</code> — сколько GB у тебя осталось\n"
    "↶ <code>история</code> — результаты последних 10 раундов\n"
    "✧ <code>бонус</code> — +100 GB раз в 30 минут\n"
    "＋ <code>донат</code> — открыть покупку доната\n"
    "⇄ <code>передать [ID] [сумма]</code> — перевести GB другому игроку\n"
    "🏆 <code>топ</code> — топ игроков по балансу\n"
    "\n"
    "❓ <b>Ответы на вопросы</b>\n"
    "\n"
    "<b>Сколько я получу, если выиграю?</b>\n"
    "→ Выплата = ставка × множитель. Ставка 1 000 GB на ×2 — выплата 2 000 GB.\n"
    "\n"
    "<b>Как передать GB другому игроку?</b>\n"
    "→ Команда «передать [ID] [сумма]» в беседе Double. Игровой ID виден в его профиле.\n"
    "\n"
    "<b>Почему не получается получить бонус?</b>\n"
    "→ Бонус +100 GB выдаётся раз в 30 минут.\n"
    "\n"
    "<b>Можно ли купить или продать GB?</b>\n"
    "→ GB — внутриигровая валюта Double. Покупка доната — команда «донат».\n"
    "\n"
    "<b>Что означает «честная игра»?</b>\n"
    "→ Множитель раунда выводится из его хеша. Хеш публикуется до конца раунда — "
    "подкрутить результат нельзя.\n"
    "\n"
    "<b>Как проверить результат раунда?</b>\n"
    "→ В итогах раунда указаны хеш игры и строка проверки честности."
)


@dataclass
class DoubleBet:
    user_id: int
    tag: str
    username: str
    mult: int
    amount: int


def _gb(n) -> str:
    return f"{n:,}".replace(",", ".")


def _mention(tag, username=None):
    tag = escape(tag or "Игрок")
    if username:
        return f'<a href="https://t.me/{escape(username)}">{tag}</a>'
    return tag


def _user_mention(user):
    tag = (user.get("tag") or "").strip() or user.get("username") or "Игрок"
    return _mention(tag, user.get("username"))


def _bet_mention(bet):
    return _mention(bet.tag, bet.username)


def _parse_gb(text):
    s = str(text).lower().replace(" ", "").replace(".", "").replace(",", "")
    s = s.replace("к", "000").replace("k", "000")
    s = s.replace("м", "000000").replace("m", "000000")
    try:
        v = int(float(s))
    except Exception:
        return None
    return v if v > 0 else None


def _draw_multiplier(game_hash: str) -> int:
    draw = int(game_hash, 16) % 100
    if draw < 50:
        return 2
    if draw < 85:
        return 3
    if draw < 96:
        return 5
    if draw < 99:
        return 10
    return 50


def mult_buttons():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=f"x{m}", callback_data=f"double:hint:{m}")
                for m in (2, 3, 5)
            ],
            [
                InlineKeyboardButton(text=f"x{m}", callback_data=f"double:hint:{m}")
                for m in (10, 50)
            ],
        ]
    )


def _font(size, bold=False):
    from PIL import ImageFont

    try:
        name = "arialbd.ttf" if bold else "arial.ttf"
        return ImageFont.truetype(name, size)
    except Exception:
        return ImageFont.load_default()


def render_double_card(mult: int, game_hash: str) -> bytes:
    from PIL import Image, ImageDraw

    width, height = 640, 360
    bg = (14, 22, 26)
    color = MULT_RGB.get(mult, (228, 238, 242))

    image = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(image)

    f_mult = _font(120, bold=True)
    f_label = _font(26)
    f_hash = _font(15)

    draw.rounded_rectangle(
        [12, 12, width - 12, height - 12], radius=28, outline=color, width=3
    )

    label = "ВЫПАЛ МНОЖИТЕЛЬ"
    tw = draw.textlength(label, font=f_label)
    draw.text(((width - tw) / 2, 60), label, font=f_label, fill=(140, 160, 168))

    mult_text = f"x{mult}"
    tw = draw.textlength(mult_text, font=f_mult)
    draw.text(((width - tw) / 2 + 4, 114 + 4), mult_text, font=f_mult, fill=(0, 0, 0))
    draw.text(((width - tw) / 2, 114), mult_text, font=f_mult, fill=color)

    short_hash = game_hash[:32]
    tw = draw.textlength(short_hash, font=f_hash)
    draw.text(((width - tw) / 2, height - 60), short_hash, font=f_hash,
              fill=(110, 130, 140))

    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def render_top_card(entries) -> bytes:
    from PIL import Image, ImageDraw

    width = 760
    row_h = 48
    height = 150 + row_h * len(entries) + 40
    bg = (14, 22, 26)

    image = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(image)

    f_title = _font(26, bold=True)
    f_row = _font(20)
    f_gb = _font(20, bold=True)

    title = "ТОП ИГРОКОВ ПО БАЛАНСУ"
    tw = draw.textlength(title, font=f_title)
    draw.text(((width - tw) / 2, 40), title, font=f_title, fill=(228, 238, 242))
    draw.line([(40, 90), (width - 40, 90)], fill=(40, 60, 68), width=2)

    rank_colors = {1: (255, 215, 0), 2: (192, 192, 192), 3: (205, 127, 50)}
    y = 110
    for rank, name, gb in entries:
        color = rank_colors.get(rank, (140, 160, 168))
        draw.text((60, y), f"{rank}.", font=f_row, fill=color)
        short = name if len(name) <= 30 else name[:29] + "…"
        draw.text((110, y), short, font=f_row, fill=(228, 238, 242))
        gb_text = f"{_gb(gb)} GB"
        gtw = draw.textlength(gb_text, font=f_gb)
        draw.text((width - 60 - gtw, y), gb_text, font=f_gb, fill=(46, 231, 138))
        y += row_h

    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


class DoubleGame:
    def __init__(self, bot, db):
        self.bot = bot
        self.db = db
        self.lock = asyncio.Lock()
        self.history = []
        self.bets = []
        self.seed = ""
        self.game_hash = ""
        self.round_token = ""
        self.round_mult = 2
        self.round_ends_at = 0.0
        self.status_msg_id = None
        self.warned = False
        self.active = False
        self.last_status = 0.0

    async def _send(self, text, reply_markup=None):
        try:
            return await self.bot.send_message(
                DOUBLE_CHAT_ID, text, reply_markup=reply_markup
            )
        except TelegramAPIError:
            return None

    async def start_round(self):
        self.seed = secrets.token_hex(16)
        self.game_hash = hashlib.md5(self.seed.encode()).hexdigest()
        self.round_mult = _draw_multiplier(self.game_hash)
        self.round_token = base64.b64encode(
            hashlib.md5(f"{self.game_hash}|{self.round_mult}".encode()).digest()
        ).decode()[:12]
        self.bets = []
        self.warned = False
        self.active = True
        self.round_ends_at = time.time() + ROUND_SECONDS
        self.status_msg_id = None
        await self._send(
            "🎲 <b>Дабл</b> — раунд открыт!\n"
            "Нажми кнопку или введи команду: «2 [сумма ставки]»",
            reply_markup=mult_buttons(),
        )
        await self.update_status()

    def build_status(self, mention=None):
        head = f"{mention}, всего поставлено: " if mention else "Всего поставлено: "
        if not self.active:
            return (
                f"💰 <b>{head}0 GB</b>\n"
                "\n"
                "Раунд ещё не начался.\n"
                "Отправь «2 [сумма ставки]», чтобы начать раунд."
            )
        total = sum(b.amount for b in self.bets)
        lines = [f"💰 <b>{head}{_gb(total)} GB</b>"]
        for m in BET_MULTIPLIERS:
            bets = [b for b in self.bets if b.mult == m]
            if not bets:
                continue
            section = [f"Ставки на x{m}:"]
            section.extend(f"{_bet_mention(b)} - {_gb(b.amount)} GB" for b in bets)
            lines.append("\n".join(section))
        remaining = max(0, int(self.round_ends_at - time.time()))
        lines.append(f"Хеш игры: <code>{self.game_hash}</code>")
        lines.append(f"До конца раунда: {remaining} сек.")
        return "\n\n".join(lines)

    async def update_status(self):
        try:
            text = self.build_status()
            if self.status_msg_id:
                try:
                    await self.bot.edit_message_text(
                        text, DOUBLE_CHAT_ID, self.status_msg_id
                    )
                    return
                except TelegramAPIError:
                    pass
            msg = await self._send(text)
            if msg:
                self.status_msg_id = msg.message_id
        except Exception:
            import traceback
            traceback.print_exc()

    async def finish_round(self):
        self.active = False
        mult = self.round_mult
        results = []
        for bet in self.bets:
            if bet.mult == mult:
                prize = bet.amount * mult
                if bet.user_id:
                    user = await self.db.get_user(bet.user_id)
                    if user:
                        await self.db.update_user(user["id"], gb=user["gb"] + prize)
                results.append(
                    f"✅ {_bet_mention(bet)} ставка {_gb(bet.amount)} GB "
                    f"на x{bet.mult} выиграла! (приз {_gb(prize)} GB)"
                )
            else:
                results.append(
                    f"❌ {_bet_mention(bet)} ставка {_gb(bet.amount)} GB "
                    f"на x{bet.mult} проиграла"
                )

        lines = [f"Выпал множитель x{mult}"]
        if results:
            lines.append("")
            lines.extend(results)
        else:
            lines.append("")
            lines.append("Ставок в раунде не было.")
        lines.append("")
        lines.append(f"Хеш игры: <code>{self.game_hash}</code>")
        lines.append(f"Проверка честности: {mult}|{self.round_token}")
        text = "\n".join(lines)

        await self._send("Итак, результаты раунда...")
        try:
            card = render_double_card(mult, self.game_hash)
        except Exception:
            import traceback
            traceback.print_exc()
            card = None
        if card:
            try:
                if len(text) <= 1024:
                    await self.bot.send_photo(
                        DOUBLE_CHAT_ID,
                        photo=BufferedInputFile(card, filename="double.png"),
                        caption=text,
                    )
                else:
                    await self.bot.send_photo(
                        DOUBLE_CHAT_ID,
                        photo=BufferedInputFile(card, filename="double.png"),
                    )
                    await self._send(text)
            except TelegramAPIError:
                await self._send(text)
        else:
            await self._send(text)

        self.history.append((mult, datetime.now()))
        self.history = self.history[-20:]

    async def accept_bet(self, msg: Message, user) -> bool:
        parts = msg.text.split()
        mult_raw = parts[0].lstrip("хxХ")
        if not mult_raw.isdigit():
            return False
        mult = int(mult_raw)
        if mult not in BET_MULTIPLIERS:
            await msg.reply("допустимые множители: x2, x3, x5, x10, x50. ❌")
            return True
        mention = _mention(
            (user.get("tag") or "").strip() or msg.from_user.first_name or "Игрок",
            msg.from_user.username,
        )
        if len(parts) < 2:
            await msg.reply(
                f"{mention}🤩, нажми кнопку ИЛИ введи команду: "
                f"«{mult} [сумма ставки]»",
                reply_markup=mult_buttons(),
            )
            return True
        amount = _parse_gb(" ".join(parts[1:]))
        if amount is None or amount < MIN_BET:
            await msg.reply(f"укажи ставку от {MIN_BET} GB. ❌")
            return True
        async with self.lock:
            if not self.active:
                await self.start_round()
            if time.time() > self.round_ends_at - 5:
                await msg.reply(
                    "до конца раунда осталось менее пяти секунд, "
                    "ставки не принимаются"
                )
                return True
            if user["gb"] < amount:
                await msg.reply(
                    f"недостаточно GB 😒\n💠 Твой баланс: {_gb(user['gb'])} GB"
                )
                return True
            await self.db.update_user(user["id"], gb=user["gb"] - amount)
            tag = (user.get("tag") or "").strip() or msg.from_user.first_name or "Игрок"
            self.bets.append(
                DoubleBet(user["id"], tag, msg.from_user.username or "", mult, amount)
            )
            await self.update_status()
        await msg.reply(
            f"{mention}, успешная ставка <b>{_gb(amount)}</b> GB на x{mult}"
        )
        return True

    async def run(self):
        while True:
            await asyncio.sleep(1)
            try:
                async with self.lock:
                    if not self.active:
                        continue
                    remaining = self.round_ends_at - time.time()
                    if remaining <= 5 and not self.warned:
                        self.warned = True
                        await self._send(
                            "До конца раунда осталось менее пяти секунд, "
                            "ставки не принимаются"
                        )
                    if remaining <= 0:
                        await self.finish_round()
                        continue
                    now = time.time()
                    if now - self.last_status >= 5:
                        self.last_status = now
                        await self.update_status()
            except Exception:
                import traceback
                traceback.print_exc()


def register_double_handlers(dispatcher, game: DoubleGame):
    from utils import normalize_command_text

    double_text = F.text.func(normalize_command_text)
    chat = F.chat.id == DOUBLE_CHAT_ID

    @dispatcher.message(chat, double_text.regexp(r"^дабл создать$"))
    async def cmd_double_create(msg: Message, user):
        async with game.lock:
            if game.active:
                await game.finish_round()
            await game.start_round()

    @dispatcher.message(chat, double_text.in_({"дабл", "история"}))
    async def cmd_double_history(msg: Message, user):
        if not game.history:
            await msg.reply("раундов ещё не было 😒")
            return
        lines = [f"{_user_mention(user)}, итоги последних завершённых раундов:", ""]
        for index, (mult, when) in enumerate(reversed(game.history[-10:]), 1):
            lines.append(
                f"{index}. {MULT_COLORS.get(mult, '⚪')} x{mult} — {when:%H:%M}"
            )
        await msg.reply("\n".join(lines))

    @dispatcher.message(chat, double_text == "банк")
    async def cmd_double_bank(msg: Message, user):
        await msg.reply(game.build_status(mention=_user_mention(user)))

    @dispatcher.message(chat, double_text.in_({"баланс", "gb"}))
    async def cmd_double_balance(msg: Message, user):
        await msg.reply(f"💠 твой баланс: {_gb(user['gb'])} GB")

    @dispatcher.message(chat, double_text == "бонус")
    async def cmd_double_bonus(msg: Message, user):
        if game.db.timer_active(user, "timers_doublebonus"):
            left = game.db.timer_left(user, "timers_doublebonus")
            await msg.reply(f"бонус можно получить через {left // 60} мин {left % 60} сек ⏳")
            return
        await game.db.update_user(user["id"], gb=user["gb"] + 100)
        await game.db.set_timer(user["id"], "timers_doublebonus", 1800)
        await msg.reply(f"{_user_mention(user)}, бонус +100 GB 💵")

    @dispatcher.message(chat, double_text == "донат")
    async def cmd_double_donate(msg: Message, user):
        await msg.reply(
            "узнать список товаров и купить донат в автоматическом режиме "
            "можно на нашем сайте: https://www.donationalerts.com/r/teenloff ✅"
        )

    @dispatcher.message(chat, double_text.regexp(r"^передать\s+(\d+)\s+(.+)$"))
    async def cmd_double_transfer(msg: Message, user):
        parts = msg.text.split()
        uid = int(parts[1])
        amount = _parse_gb(parts[2])
        if amount is None:
            await msg.reply("использование: «передать [ID] [сумма]»")
            return
        target = await game.db.get_user_by_uid(uid)
        if not target or target["uid"] == user["uid"]:
            await msg.reply("укажите ID игрока из его профиля. 😒")
            return
        if not await game.db.transfer_gb(user["id"], target["id"], amount):
            await msg.reply(
                f"недостаточно GB 😒\n💠 Твой баланс: {_gb(user['gb'])} GB"
            )
            return
        await msg.reply(
            f"вы перевели {_gb(amount)} GB игроку {_mention(target['tag'], target.get('username'))} 💸\n"
            f"💠 Остаток: {_gb(user['gb'] - amount)} GB"
        )

    @dispatcher.message(chat, double_text == "топ")
    async def cmd_double_top(msg: Message, user):
        users = await game.db.get_all_users()
        ordered = sorted(users, key=lambda x: x["gb"], reverse=True)
        top = ordered[:10]
        lines = [f"{_user_mention(user)}, топ игроков по балансу:"]
        for i, u in enumerate(top):
            medal = KEYCAPS.get(str(i + 1))
            lines.append(f"{medal} {_mention(u['tag'], u.get('username'))} — {_gb(u['gb'])} GB")
        my_rank = next(
            (i + 1 for i, u in enumerate(ordered) if u["id"] == user["id"]), None
        )
        if my_rank:
            rank_caps = "➡" + "".join(KEYCAPS[d] for d in str(my_rank))
            lines.append("——————————————")
            lines.append(f"{rank_caps} {_user_mention(user)} — {_gb(user['gb'])} GB")
        text = "\n".join(lines)
        card = render_top_card(
            [(i + 1, u["tag"], u["gb"]) for i, u in enumerate(top)]
        )
        try:
            if len(text) <= 1024:
                await msg.reply_photo(
                    photo=BufferedInputFile(card, filename="top.png"),
                    caption=text,
                )
            else:
                await msg.reply_photo(
                    photo=BufferedInputFile(card, filename="top.png"),
                )
                await msg.reply(text)
        except TelegramAPIError:
            await msg.reply(text)

    @dispatcher.message(chat, double_text.in_({"/help", "help", "помощь"}))
    async def cmd_double_help(msg: Message, user):
        await msg.reply(DOUBLE_HELP_TEXT)

    @dispatcher.message(chat, double_text.regexp(r"^(?:[хx]\s*)?\d+$"))
    async def cmd_double_hint(msg: Message, user):
        mult = msg.text.split()[0].lstrip("хxХ")
        mention = _mention(
            (user.get("tag") or "").strip() or msg.from_user.first_name or "Игрок",
            msg.from_user.username,
        )
        await msg.reply(
            f"{mention}🤩, нажми кнопку ИЛИ введи команду: «{mult} [сумма ставки]»",
            reply_markup=mult_buttons(),
        )

    @dispatcher.message(chat, double_text.regexp(r"^(?:[хx]\s*)?\d+\s+\S.*$"))
    async def cmd_double_bet(msg: Message, user):
        await game.accept_bet(msg, user)

    @dispatcher.callback_query(F.data.startswith("double:hint:"))
    async def cmd_double_hint_cb(callback: CallbackQuery):
        mult = callback.data.rsplit(":", 1)[-1]
        await callback.answer(
            f"Введи «{mult} [сумма ставки]», чтобы поставить на x{mult}"
        )