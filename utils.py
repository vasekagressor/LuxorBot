import random

COMMAND_ALIASES = {
    "help": "помощь",
    "commands": "помощь",
    "cmds": "помощь",
    "menu": "меню",
    "profile": "профиль",
    "balance": "баланс",
    "bonus": "бонус",
    "top": "топ",
    "top_money": "топ деньги",
    "shop": "магазин",
    "sell": "продать",
    "work": "работа",
    "transfer": "передать",
    "bank": "банк",
    "casino": "казино",
    "report": "репорт",
    "referral": "реф",
    "donate": "донат",
    "rules": "правила",
}


def normalize_command_text(text):
    """Нижний регистр + соответствие slash-команды и английских алиасов русским словам."""
    if not isinstance(text, str) or not text:
        return text
    lowered = text.lower()
    stripped = lowered.lstrip("/")
    parts = stripped.split(maxsplit=1)
    command = parts[0].split("@")[0]
    alias = COMMAND_ALIASES.get(command)
    if alias is None:
        return lowered
    rest = parts[1] if len(parts) > 1 else ""
    return alias if not rest else f"{alias} {rest}"


def sp(int_):
    int_ = str(int(int_))
    parts = []
    while len(int_) > 3:
        parts.insert(0, int_[-3:])
        int_ = int_[:-3]
    parts.insert(0, int_)
    return ".".join(parts)

def rn(int_, fixed=0):
    if int_ is None:
        return None
    if int_ == 0:
        return "0"
    suffixes = ['', 'тыс', 'млн', 'млрд', 'трлн']
    try:
        k = 0
        val = float(int_)
        while val >= 1000 and k < len(suffixes) - 1:
            val /= 1000
            k += 1
        if k == 0:
            return str(int(int_))
        return f"{val:.1f}{suffixes[k]}"
    except Exception:
        return "ДОХЕРА"

def gi(int_):
    return "".join(f"{d}&#8419;" for d in str(int_))

def decl(n, titles):
    if n % 10 == 1 and n % 100 != 11:
        return titles[0]
    if 2 <= n % 10 <= 4 and (n % 100 < 10 or n % 100 >= 20):
        return titles[1]
    return titles[2]

def rnd(x, y=None):
    if y:
        return random.randint(x, y)
    return random.randint(0, x)

def pick(array):
    return random.choice(array)

ROTATE_TEXT = {
    'q':'q','w':'ʍ','e':'ǝ','r':'ɹ','t':'ʇ','y':'ʎ','u':'u','i':'ᴉ','o':'o','p':'p',
    'a':'ɐ','s':'s','d':'d','f':'ɟ','g':'ƃ','h':'ɥ','j':'ɾ','k':'ʞ','l':'l',
    'z':'z','x':'x','c':'ɔ','v':'ʌ','b':'b','n':'n','m':'ɯ',
    'й':'ņ','ц':'ǹ','у':'ʎ','к':'ʞ','е':'ǝ','н':'н','г':'ɹ','ш':'m','щ':'m','з':'ε',
    'х':'х','ъ':'q','ф':'ф','ы':'ıq','в':'ʚ','а':'ɐ','п':'u','р':'d','о':'о','л':'v',
    'д':'ɓ','ж':'ж','э':'є','я':'ʁ','ч':'һ','с':'ɔ','м':'w','и':'и','т':'ɯ','ь':'q',
    'б':'ƍ','ю':'oı'
}