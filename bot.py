# ============================================================
#  🎅 Бот «Тайный Санта» на Python (библиотека pyTelegramBotAPI)
#
#  Что умеет:
#   • много игр одновременно: у каждой компании своя комната
#     с кодом и ссылкой-приглашением
#   • один человек может играть в нескольких играх (вуз, друзья, семья)
#     и переключаться между ними (раздел «🏠 Игры» → «🔄 Мои игры»)
#   • кнопки разложены по разделам, чтобы не путаться
#   • в анонимный чат можно слать текст, стикеры, фото, голосовые, гифки
#   • регистрация участников и жеребьёвка (никто не дарит сам себе)
#   • бюджет и дата обмена (задаёт организатор)
#   • вишлист (добавить / посмотреть / очистить)
#   • анонимный чат Санта <-> подопечный
#   • генератор идей подарка (по вишлисту или без него)
#   • статус подарка (купил / упаковал / вручил)
#   • тайник: Санта прячет подарок и пишет подсказку, где искать
#   • отсчёт до дня обмена
#   • новогоднее предсказание
#   • картинки к каждому действию, коллажи идей, мемы и стикеры
#
#  Установка:  pip install pyTelegramBotAPI
#  Запуск:     python bot.py  (нужна переменная окружения BOT_TOKEN)
# ============================================================

import json
import os
import random
import string
from datetime import datetime, date

import telebot
from telebot import types

# Токен бота выдаёт @BotFather в Telegram.
# Его НЕ храним в коде (код лежит на GitHub в открытом доступе).
# Токен задаётся в настройках хостинга как переменная окружения BOT_TOKEN.
TOKEN = os.environ.get("BOT_TOKEN")
if not TOKEN:
    raise SystemExit("Не найден токен! Добавьте переменную окружения BOT_TOKEN в настройках хостинга.")

bot = telebot.TeleBot(TOKEN)

try:
    FOLDER = os.path.dirname(os.path.abspath(__file__))   # папка, где лежит этот файл
except NameError:
    FOLDER = os.getcwd()                                  # в Google Colab — текущая папка
DATA_FILE = os.path.join(os.environ.get("DATA_DIR", FOLDER), "santa_games.json")  # сюда сохраняются все игры
IMAGES = os.path.join(FOLDER, "images")                   # папка с картинками
MAX_WISHES = 5                  # максимум желаний в вишлисте


# ------------------------------------------------------------
#  ХРАНЕНИЕ ДАННЫХ
#
#  data = {
#      "games": {                      <- все игры (комнаты)
#          "K7M2QX": {                 <- код комнаты
#              "title": "Медиа 2 курс",
#              "organizer": "123456",
#              "budget": "до 1000 ₽",
#              "date": "27.12.2026",
#              "started": False,
#              "players": {            <- участники этой комнаты
#                  "123456": {"name": ..., "username": ..., "wishes": [...],
#                             "ward": ..., "status": ..., "place": ...}
#              }
#          }
#      },
#      "users": {                      <- в каких играх состоит человек
#          "123456": {"games": ["K7M2QX", "P4Z8LA"],   <- все его игры
#                     "current": "K7M2QX"}             <- игра, открытая сейчас
#      }
#  }
# ------------------------------------------------------------

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            loaded = json.load(f)
        # совместимость со старой версией, где у человека была одна игра-строка
        for uid, value in loaded["users"].items():
            if isinstance(value, str):
                loaded["users"][uid] = {"games": [value], "current": value}
        return loaded
    return {"games": {}, "users": {}}


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


data = load_data()


# ------------------------------------------------------------
#  ТЕКСТЫ И СПИСКИ
# ------------------------------------------------------------

# Кнопки главного меню
BTN_MY_WISH = "🎁 Мой вишлист"
BTN_ADD_WISH = "➕ Добавить желание"
BTN_CLEAR_WISH = "🗑 Очистить вишлист"
BTN_WARD = "👤 Мой подопечный"
BTN_IDEA = "💡 Идея подарка"
BTN_TO_WARD = "✉️ Написать подопечному"
BTN_TO_SANTA = "✉️ Написать Санте"
BTN_STATUS = "📦 Статус подарка"
BTN_HIDE = "📍 Спрятать подарок"
BTN_FIND = "🔍 Где мой подарок?"
BTN_COUNTDOWN = "⏳ Сколько до обмена"
BTN_PREDICT = "🔮 Предсказание"
BTN_MEME = "😂 Новогодний мем"
BTN_GAME = "🏠 Моя игра"
BTN_SWITCH = "🔄 Мои игры"

# Разделы главного меню. Кнопка раздела открывает свои кнопки.
SEC_WISH = "📝 Вишлист"
SEC_SANTA = "🎅 Я Санта"
SEC_MY_SANTA = "📬 Мой Санта"
SEC_FUN = "✨ Развлечения"
SEC_GAMES = "🏠 Игры"
BTN_BACK = "⬅️ Главное меню"

# Словарь: раздел -> список его кнопок (вложенная структура)
SECTIONS = {
    SEC_WISH: [BTN_MY_WISH, BTN_ADD_WISH, BTN_CLEAR_WISH],
    SEC_SANTA: [BTN_WARD, BTN_IDEA, BTN_TO_WARD, BTN_STATUS, BTN_HIDE],
    SEC_MY_SANTA: [BTN_TO_SANTA, BTN_FIND],
    SEC_FUN: [BTN_PREDICT, BTN_MEME, BTN_COUNTDOWN],
    SEC_GAMES: [BTN_GAME, BTN_SWITCH],
}

SECTION_HINTS = {
    SEC_WISH: "📝 Вишлист: что ты хочешь получить",
    SEC_SANTA: "🎅 Ты Санта: всё про твоего подопечного и подарок для него",
    SEC_MY_SANTA: "📬 Твой Санта: напиши ему или найди спрятанный подарок",
    SEC_FUN: "✨ Развлечения: предсказания, мемы и отсчёт до праздника",
    SEC_GAMES: "🏠 Игры: информация и переключение между играми\n"
               "➕ Новая игра: /newgame   🔑 Вступить: /join КОД",
}

# Все кнопки вместе (нужно, чтобы понять, что человек нажал кнопку, а не написал текст)
ALL_BUTTONS = [BTN_BACK] + list(SECTIONS.keys())
for buttons in SECTIONS.values():
    ALL_BUTTONS += buttons

PREDICTIONS = [
    "В новом году тебя ждёт неожиданная поездка ✈️",
    "Этот год принесёт тебе новое хобби, которое затянет надолго 🎨",
    "Скоро ты встретишь человека, который сильно тебя вдохновит ✨",
    "Все дедлайны в этом году будут сдаваться вовремя (почти) 📚",
    "Тебя ждёт крупная удача — главное, не проспи её ☕",
    "В новом году ты наконец-то выспишься. Хотя бы раз 😴",
    "Твоя идея, которую ты откладываешь, выстрелит 🚀",
    "Год будет щедрым на тёплые встречи с друзьями 🫶",
    "Тебя ждёт подарок, о котором ты давно мечтаешь 🎁",
    "В этом году ты будешь чаще смеяться, чем грустить 😄",
]

# Идеи подарков по ключевым словам из вишлиста.
# Если в желании встречается кусочек слова слева — бот предложит идеи справа.
KEYWORD_IDEAS = {
    "книг": ["красивая закладка", "книжный фонарик", "подарочный сертификат в книжный"],
    "кофе": ["необычный молотый кофе", "термокружка", "набор сиропов для кофе"],
    "чай": ["набор чая с разными вкусами", "заварник-капсула", "медовый набор"],
    "свеч": ["ароматическая свеча", "набор аромапалочек", "подсвечник"],
    "уход": ["набор масок для лица", "крем для рук", "бальзам для губ"],
    "космет": ["мини-набор косметики", "косметичка", "патчи для глаз"],
    "музык": ["стикеры с любимой группой", "виниловая пластинка", "чехол для наушников"],
    "рис": ["скетчбук", "набор маркеров", "акварельные карандаши"],
    "игр": ["настольная игра", "колода карт с заданиями", "головоломка"],
    "спорт": ["бутылка для воды", "резинки для фитнеса", "спортивные носки"],
    "путешеств": ["обложка для паспорта", "дорожная подушка", "карта-скретч"],
    "носк": ["носки с новогодним принтом", "тёплые шерстяные носки"],
}

# Какой папке с коллажами соответствует ключевое слово:
# картинки лежат в images/ideas/<папка>/
IDEA_PICTURES = {
    "книг": "books", "кофе": "coffee", "чай": "tea", "свеч": "candles",
    "уход": "skincare", "космет": "makeup", "музык": "music", "рис": "art",
    "игр": "games", "спорт": "sport", "путешеств": "travel", "носк": "socks",
}

# Идеи на случай, если вишлист пустой или ничего не совпало
GENERIC_IDEAS = [
    "уютный плед", "кружка с прикольной надписью", "набор вкусного шоколада",
    "гирлянда для комнаты", "ежедневник на новый год", "ароматическая свеча",
    "тёплые носки", "набор стикеров", "мини-растение в горшке", "пазл",
]

STATUS_TEXTS = {
    "bought": "🛍 Твой Санта уже купил подарок!",
    "packed": "🎀 Твой Санта упаковал подарок!",
    "given": "🎉 Подарок вручён! С Новым годом!",
}


# ------------------------------------------------------------
#  КАРТИНКИ
# ------------------------------------------------------------

def random_picture(folder):
    """Случайная картинка из папки или None, если картинок там нет."""
    path = os.path.join(IMAGES, folder)
    if not os.path.isdir(path):
        return None
    files = [f for f in os.listdir(path) if f.lower().endswith((".jpg", ".jpeg", ".png", ".gif"))]
    if not files:
        return None
    return os.path.join(path, random.choice(files))


def send_pic(chat_id, picture, text, **kwargs):
    """Отправляет картинку с подписью. Если картинки нет — просто текст.
    picture — это либо название плашки ("draw", "wishlist"...), либо путь к файлу."""
    if picture and not os.path.exists(picture):
        picture = os.path.join(IMAGES, "banners", picture + ".png")
    if picture and os.path.exists(picture):
        with open(picture, "rb") as photo:
            if len(text) <= 1024:   # у подписи к фото в Telegram лимит 1024 символа
                bot.send_photo(chat_id, photo, caption=text, **kwargs)
            else:
                bot.send_photo(chat_id, photo)
                bot.send_message(chat_id, text, **kwargs)
    else:
        bot.send_message(chat_id, text, **kwargs)


def send_sticker(chat_id, name):
    """Отправляет наш стикер из images/stickers (формат .webp)."""
    path = os.path.join(IMAGES, "stickers", name + ".webp")
    if os.path.exists(path):
        with open(path, "rb") as sticker:
            bot.send_sticker(chat_id, sticker)


def send_meme(chat_id, text, **kwargs):
    """Отправляет текст вместе со случайным мемом из images/memes.
    Если мемов нет — с плашкой приветствия."""
    send_pic(chat_id, random_picture("memes") or "welcome", text, **kwargs)


# ------------------------------------------------------------
#  КОМНАТЫ (ИГРЫ)
# ------------------------------------------------------------

def new_code():
    """Придумывает новый уникальный код комнаты из 6 символов.
    Цикл while: генерируем код, пока не получится такой, которого ещё нет."""
    alphabet = string.ascii_uppercase + string.digits
    code = "".join(random.choice(alphabet) for _ in range(6))
    while code in data["games"]:
        code = "".join(random.choice(alphabet) for _ in range(6))
    return code


bot_username = None


def invite_link(code):
    """Ссылка-приглашение: человек открывает её и сразу попадает в нужную комнату."""
    global bot_username
    if bot_username is None:
        bot_username = bot.get_me().username   # узнаём имя бота у Telegram один раз
    return f"https://t.me/{bot_username}?start={code}"


def get_game(uid):
    """Возвращает (код, игра) для игры, которая открыта у человека сейчас, или (None, None)."""
    user = data["users"].get(uid)
    if not user or user["current"] not in data["games"]:
        return None, None
    return user["current"], data["games"][user["current"]]


def add_to_game(uid, code):
    """Добавляет игру в список игр человека и делает её текущей."""
    user = data["users"].setdefault(uid, {"games": [], "current": None})
    if code not in user["games"]:
        user["games"].append(code)
    user["current"] = code


def remove_from_game(uid, code):
    """Убирает игру из списка человека. Текущей становится последняя оставшаяся."""
    user = data["users"].get(uid)
    if not user:
        return
    if code in user["games"]:
        user["games"].remove(code)
    if user["current"] == code:
        user["current"] = user["games"][-1] if user["games"] else None
    if not user["games"]:
        del data["users"][uid]


def contact(player):
    """Имя и ник в Telegram, например: Аня (@anya_s)."""
    if player.get("username"):
        return f"{player['name']} (@{player['username']})"
    return player["name"]


def tag(game):
    """Подпись, из какой игры пришло сообщение (важно, если игр несколько)."""
    return f"🎄 {game['title']}\n"


# ------------------------------------------------------------
#  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ------------------------------------------------------------

def main_menu():
    """Главное меню: только 5 кнопок-разделов."""
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(*[types.KeyboardButton(b) for b in SECTIONS])
    return kb


def section_menu(section):
    """Кнопки одного раздела + кнопка «назад»."""
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(*[types.KeyboardButton(b) for b in SECTIONS[section]])
    kb.add(types.KeyboardButton(BTN_BACK))
    return kb


def get_player(message, code=None):
    """Возвращает (код, игра, участник).
    code — какую игру взять; если не указан, берём текущую игру человека."""
    uid = str(message.from_user.id)
    if code is None:
        code, game = get_game(uid)
    else:
        game = data["games"].get(code)
    if game is None or uid not in game["players"]:
        bot.send_message(message.chat.id,
                         "Ты пока не в игре 🙈\n"
                         "Создай свою: /newgame\nили вступи в игру друзей: /join КОД")
        return None, None, None
    return code, game, game["players"][uid]


def game_started(message, game):
    """Проверяет, прошла ли жеребьёвка в этой игре."""
    if not game["started"]:
        bot.send_message(message.chat.id,
                         f"{tag(game)}Жеребьёвки ещё не было ⏳ Дождись, когда организатор её запустит.")
        return False
    return True


def find_santa(game, uid):
    """Ищет, кто является Сантой для участника uid в этой игре."""
    for pid, p in game["players"].items():
        if p["ward"] == uid:
            return pid
    return None


def is_cancel(message):
    """Если вместо ответа человек нажал кнопку или команду — отменяем ввод."""
    return message.text is not None and (message.text in ALL_BUTTONS or message.text.startswith("/"))


def wishes_text(player):
    if not player["wishes"]:
        return "вишлист пока пустой"
    return "\n".join(f"• {w}" for w in player["wishes"])


def game_info(code, game):
    return (f"🏠 Игра «{game['title']}»\n"
            f"Код: {code}\n"
            f"Бюджет: {game['budget']}\nДата обмена: {game['date']}\n"
            f"Участников: {len(game['players'])}\n\n"
            f"Ссылка-приглашение:\n{invite_link(code)}")


# ------------------------------------------------------------
#  МЕНЮ ПО РАЗДЕЛАМ
# ------------------------------------------------------------

@bot.message_handler(func=lambda m: m.text in SECTIONS)
def open_section(message):
    bot.send_message(message.chat.id, SECTION_HINTS[message.text], reply_markup=section_menu(message.text))


@bot.message_handler(func=lambda m: m.text == BTN_BACK)
def back(message):
    code, game = get_game(str(message.from_user.id))
    title = f"Игра «{game['title']}»\n" if game else ""
    bot.send_message(message.chat.id, f"{title}Главное меню 🎄", reply_markup=main_menu())


# ------------------------------------------------------------
#  СТАРТ И ВСТУПЛЕНИЕ В ИГРУ
# ------------------------------------------------------------

@bot.message_handler(commands=["start"])
def start(message):
    uid = str(message.from_user.id)
    parts = message.text.split()

    # Человек пришёл по ссылке-приглашению: /start КОД
    if len(parts) > 1:
        try_join(message, parts[1].upper())
        return

    code, game = get_game(uid)
    if game:
        bot.send_message(message.chat.id,
                         f"Сейчас открыта игра «{game['title']}» 🎄\n"
                         "Переключиться между играми: раздел «🏠 Игры»\nНовая игра: /newgame",
                         reply_markup=main_menu())
        return

    send_meme(message.chat.id,
              "Хо-хо-хо! 🎅 Добро пожаловать в Тайного Санту!\n\n"
              "Как это работает:\n"
              "1️⃣ Организатор создаёт игру и отправляет друзьям ссылку\n"
              "2️⃣ Все заполняют вишлисты\n"
              "3️⃣ Бот тайно решает, кто кому дарит подарок\n"
              "4️⃣ Санты анонимно переписываются с подопечными и прячут подарки в тайники 🎁\n\n"
              "Можно играть сразу в нескольких компаниях — в вузе, с друзьями, с семьёй.\n\n"
              "▶️ Создать свою игру: /newgame\n"
              "🔑 Вступить в игру друзей: /join КОД (или просто открой их ссылку)")


@bot.message_handler(commands=["join"])
def join(message):
    parts = message.text.split()
    if len(parts) < 2:
        bot.send_message(message.chat.id, "Напиши код после команды, например: /join K7M2QX")
        return
    try_join(message, parts[1].upper())


def try_join(message, code):
    uid = str(message.from_user.id)
    if code not in data["games"]:
        bot.send_message(message.chat.id, "Игры с таким кодом нет 🤔 Проверь код у организатора.")
        return
    game = data["games"][code]
    if uid in game["players"]:
        add_to_game(uid, code)   # просто делаем эту игру текущей
        save_data()
        bot.send_message(message.chat.id, f"Ты уже в игре «{game['title']}» — открыла её 🎄",
                         reply_markup=main_menu())
        return
    if game["started"]:
        bot.send_message(message.chat.id, "В этой игре жеребьёвка уже прошла, присоединиться нельзя 😔")
        return
    msg = bot.send_message(message.chat.id,
                           f"Ты вступаешь в игру «{game['title']}» 🎄\nКак тебя зовут? Напиши имя:")
    bot.register_next_step_handler(msg, save_name, code)


def save_name(message, code):
    if is_cancel(message) or not message.text:
        bot.send_message(message.chat.id, "Нужно просто написать имя. Попробуй вступить ещё раз.")
        return
    if code not in data["games"] or data["games"][code]["started"]:
        bot.send_message(message.chat.id, "Эта игра уже недоступна 😔")
        return
    uid = str(message.from_user.id)
    game = data["games"][code]
    game["players"][uid] = {
        "name": message.text.strip(),
        "username": message.from_user.username or "",   # ник в Telegram (может не быть)
        "wishes": [],
        "ward": None,      # кому этот человек дарит подарок
        "status": "",      # статус подарка
        "place": "",       # где спрятан подарок
    }
    add_to_game(uid, code)
    save_data()
    send_pic(message.chat.id, "registered",
             f"Готово, {message.text.strip()}! Ты в игре «{game['title']}» 🎉\n"
             "Пока ждём жеребьёвку — заполни вишлист в разделе «📝 Вишлист».",
             reply_markup=main_menu())

    # Сообщаем организатору, что пришёл новый участник
    if game["organizer"] != uid:
        bot.send_message(int(game["organizer"]),
                         f"{tag(game)}👋 В игру вступил(а): {contact(game['players'][uid])}\n"
                         f"Теперь участников: {len(game['players'])}")


@bot.message_handler(commands=["leave"])
def leave(message):
    uid = str(message.from_user.id)
    code, game = get_game(uid)
    if game is None:
        bot.send_message(message.chat.id, "Ты не состоишь ни в одной игре.")
        return
    if game["started"]:
        bot.send_message(message.chat.id, "После жеребьёвки выйти нельзя — тебя уже ждёт подарок 🎁")
        return
    if game["organizer"] == uid:
        bot.send_message(message.chat.id, "Ты организатор. Чтобы удалить игру целиком: /reset")
        return
    del game["players"][uid]
    remove_from_game(uid, code)
    save_data()
    bot.send_message(message.chat.id, f"Ты вышел(ла) из игры «{game['title']}».")


# ------------------------------------------------------------
#  НЕСКОЛЬКО ИГР: список и переключение
# ------------------------------------------------------------

@bot.message_handler(func=lambda m: m.text == BTN_SWITCH)
def my_games(message):
    uid = str(message.from_user.id)
    user = data["users"].get(uid)
    if not user:
        bot.send_message(message.chat.id, "У тебя пока нет игр. Создай: /newgame или вступи: /join КОД")
        return
    kb = types.InlineKeyboardMarkup()
    for code in user["games"]:
        game = data["games"][code]
        mark = "✅ " if code == user["current"] else ""
        kb.add(types.InlineKeyboardButton(f"{mark}{game['title']}", callback_data=f"switch:{code}"))
    bot.send_message(message.chat.id,
                     f"Твои игры ({len(user['games'])}). Нажми, чтобы открыть нужную:\n"
                     "➕ Новая игра: /newgame   🔑 Вступить: /join КОД",
                     reply_markup=kb)


@bot.callback_query_handler(func=lambda call: call.data.startswith("switch:"))
def switch_game(call):
    uid = str(call.from_user.id)
    code = call.data.split(":")[1]
    if code not in data["users"].get(uid, {}).get("games", []):
        bot.answer_callback_query(call.id, "Этой игры больше нет")
        return
    data["users"][uid]["current"] = code
    save_data()
    game = data["games"][code]
    bot.answer_callback_query(call.id, f"Открыта игра «{game['title']}»")
    bot.send_message(call.message.chat.id,
                     f"Теперь открыта игра «{game['title']}» 🎄\nВсе кнопки меню работают для неё.",
                     reply_markup=main_menu())


# ------------------------------------------------------------
#  СОЗДАНИЕ ИГРЫ (организатор)
#  Ответы по шагам собираем в словарь new_game, а в конце создаём комнату.
# ------------------------------------------------------------

@bot.message_handler(commands=["newgame"])
def newgame(message):
    msg = bot.send_message(message.chat.id,
                           "Создаём новую игру 👑\nКак назовём компанию? Например: Медиа 2 курс")
    bot.register_next_step_handler(msg, ask_budget, {})


def ask_budget(message, new_game):
    if is_cancel(message) or not message.text:
        bot.send_message(message.chat.id, "Создание отменено. Начать заново: /newgame")
        return
    new_game["title"] = message.text.strip()
    msg = bot.send_message(message.chat.id, "Какой бюджет подарка? Например: до 1000 ₽")
    bot.register_next_step_handler(msg, ask_date, new_game)


def ask_date(message, new_game):
    if is_cancel(message) or not message.text:
        bot.send_message(message.chat.id, "Создание отменено. Начать заново: /newgame")
        return
    new_game["budget"] = message.text.strip()
    msg = bot.send_message(message.chat.id, "Когда обмен подарками? Напиши дату в формате ДД.ММ.ГГГГ")
    bot.register_next_step_handler(msg, ask_org_name, new_game)


def ask_org_name(message, new_game):
    if is_cancel(message) or not message.text:
        bot.send_message(message.chat.id, "Создание отменено. Начать заново: /newgame")
        return
    try:
        datetime.strptime(message.text.strip(), "%d.%m.%Y")   # проверяем формат даты
    except ValueError:
        msg = bot.send_message(message.chat.id, "Не получилось понять дату 🙈 Пример: 27.12.2026")
        bot.register_next_step_handler(msg, ask_org_name, new_game)
        return
    new_game["date"] = message.text.strip()
    msg = bot.send_message(message.chat.id, "И последнее: как тебя зовут в этой игре? (ты тоже участвуешь)")
    bot.register_next_step_handler(msg, create_game, new_game)


def create_game(message, new_game):
    if is_cancel(message) or not message.text:
        bot.send_message(message.chat.id, "Создание отменено. Начать заново: /newgame")
        return
    uid = str(message.from_user.id)
    code = new_code()
    data["games"][code] = {
        "title": new_game["title"],
        "organizer": uid,
        "budget": new_game["budget"],
        "date": new_game["date"],
        "started": False,
        "players": {
            uid: {"name": message.text.strip(), "username": message.from_user.username or "",
                  "wishes": [], "ward": None, "status": "", "place": ""},
        },
    }
    add_to_game(uid, code)
    save_data()
    send_pic(message.chat.id, "welcome",
             "Игра создана! 🎄\n\n" + game_info(code, data["games"][code]) + "\n\n"
             "Перешли ссылку друзьям — по ней они сразу попадут в твою игру.\n"
             "Участники: /players\nЖеребьёвка: /draw (когда соберутся все)",
             reply_markup=main_menu())


# ------------------------------------------------------------
#  КОМАНДЫ ОРГАНИЗАТОРА (работают для текущей игры)
# ------------------------------------------------------------

@bot.message_handler(commands=["players"])
def show_players(message):
    code, game, player = get_player(message)
    if not game:
        return
    # Сортировка: выводим участников по алфавиту
    sorted_players = sorted(game["players"].values(), key=lambda p: p["name"])
    names = "\n".join(f"• {contact(p)}" for p in sorted_players)
    bot.send_message(message.chat.id, f"Участники «{game['title']}» ({len(game['players'])}):\n{names}")


@bot.message_handler(commands=["draw"])
def draw(message):
    uid = str(message.from_user.id)
    code, game, player = get_player(message)
    if not game:
        return
    if uid != game["organizer"]:
        bot.send_message(message.chat.id, f"{tag(game)}Жеребьёвку запускает только организатор.")
        return
    if game["started"]:
        bot.send_message(message.chat.id, f"{tag(game)}Жеребьёвка уже была.")
        return
    if len(game["players"]) < 3:
        bot.send_message(message.chat.id, f"{tag(game)}Нужно хотя бы 3 участника.")
        return

    # Сердце игры: перемешиваем участников и ставим их в круг.
    # Каждый дарит следующему, последний — первому. Так никто не дарит сам себе.
    ids = list(game["players"].keys())
    random.shuffle(ids)
    for i in range(len(ids)):
        giver = ids[i]
        receiver = ids[(i + 1) % len(ids)]
        game["players"][giver]["ward"] = receiver

    # Проверка через множество: если все подопечные разные,
    # то размер множества равен числу участников
    wards = {p["ward"] for p in game["players"].values()}
    assert len(wards) == len(ids), "Ошибка жеребьёвки"

    game["started"] = True
    save_data()

    # Рассылаем каждому его подопечного (с ником, чтобы было легко найти человека)
    for giver_id, giver in game["players"].items():
        ward = game["players"][giver["ward"]]
        send_pic(int(giver_id), "draw",
                 f"🎅 Жеребьёвка в игре «{game['title']}» прошла!\n"
                 f"Ты Тайный Санта для: {contact(ward)}\n\n"
                 f"Бюджет: {game['budget']}\nДата обмена: {game['date']}\n\n"
                 f"Вишлист:\n{wishes_text(ward)}\n\nТсс... никому не говори! 🤫")
        send_sticker(int(giver_id), "02_secret")
    bot.send_message(message.chat.id, "Готово! Всем разосланы их подопечные 🎁")


@bot.message_handler(commands=["reset"])
def reset(message):
    """Организатор удаляет текущую игру целиком."""
    uid = str(message.from_user.id)
    code, game = get_game(uid)
    if game is None or game["organizer"] != uid:
        bot.send_message(message.chat.id, "Удалить игру может только её организатор "
                                          "(сначала открой её через «🔄 Мои игры»).")
        return
    for pid in game["players"]:
        remove_from_game(pid, code)
        if pid != uid:
            bot.send_message(int(pid), f"Организатор удалил игру «{game['title']}» 😔")
    del data["games"][code]
    save_data()
    bot.send_message(message.chat.id, f"Игра «{game['title']}» удалена.")


@bot.message_handler(func=lambda m: m.text == BTN_GAME)
def my_game(message):
    code, game, player = get_player(message)
    if game:
        bot.send_message(message.chat.id, game_info(code, game))


# ------------------------------------------------------------
#  ВИШЛИСТ (у каждой игры свой вишлист)
# ------------------------------------------------------------

@bot.message_handler(func=lambda m: m.text == BTN_MY_WISH)
def my_wishlist(message):
    code, game, player = get_player(message)
    if player:
        send_pic(message.chat.id, "wishlist", f"{tag(game)}🎁 Твой вишлист:\n{wishes_text(player)}")


@bot.message_handler(func=lambda m: m.text == BTN_ADD_WISH)
def ask_wish(message):
    code, game, player = get_player(message)
    if not player:
        return
    if len(player["wishes"]) >= MAX_WISHES:
        bot.send_message(message.chat.id, f"В вишлисте уже {MAX_WISHES} желаний — это максимум.")
        return
    msg = bot.send_message(message.chat.id, f"{tag(game)}Напиши, что бы ты хотел(а) получить:")
    # передаём код игры дальше, чтобы желание попало именно в неё
    bot.register_next_step_handler(msg, save_wish, code)


def save_wish(message, code):
    if is_cancel(message) or not message.text:
        bot.send_message(message.chat.id, "Ввод отменён.")
        return
    uid = str(message.from_user.id)
    code, game, player = get_player(message, code)
    if not player:
        return
    wish = message.text.strip()
    player["wishes"].append(wish)
    save_data()
    kirkorov = os.path.join(IMAGES, "memes", "meme_kirkorov.png")
    send_pic(message.chat.id, kirkorov, f"Добавлено в вишлист: {wish} ✅")

    # Если жеребьёвка уже прошла — сообщаем Санте, что вишлист обновился
    santa_id = find_santa(game, uid)
    if game["started"] and santa_id:
        bot.send_message(int(santa_id), f"{tag(game)}📝 Твой подопечный добавил желание: {wish}")


@bot.message_handler(func=lambda m: m.text == BTN_CLEAR_WISH)
def clear_wishlist(message):
    code, game, player = get_player(message)
    if player:
        player["wishes"] = []
        save_data()
        bot.send_message(message.chat.id, f"{tag(game)}Вишлист очищен 🗑")


# ------------------------------------------------------------
#  ПОДОПЕЧНЫЙ И ИДЕИ ПОДАРКОВ
# ------------------------------------------------------------

@bot.message_handler(func=lambda m: m.text == BTN_WARD)
def my_ward(message):
    code, game, player = get_player(message)
    if not player or not game_started(message, game):
        return
    ward = game["players"][player["ward"]]
    send_pic(message.chat.id, "ward",
             f"{tag(game)}👤 Ты даришь подарок: {contact(ward)}\nБюджет: {game['budget']}\n\n"
             f"Вишлист:\n{wishes_text(ward)}")


def gift_idea(ward):
    """Подбирает идею подарка: сначала по вишлисту, потом — любую.
    Возвращает кортеж (текст, картинка)."""
    matched = []
    for wish in ward["wishes"]:
        for key, ideas in KEYWORD_IDEAS.items():
            if key in wish.lower():
                for idea in ideas:
                    matched.append((idea, wish, key))
    if matched:
        idea, wish, key = random.choice(matched)
        picture = random_picture(os.path.join("ideas", IDEA_PICTURES[key]))
        return f"💡 Попробуй: {idea}\n(в вишлисте есть «{wish}»)", picture
    general = random_picture(os.path.join("ideas", "general"))
    if ward["wishes"]:
        return f"💡 Можно взять прямо из вишлиста: {random.choice(ward['wishes'])}", general
    return f"💡 Вишлист пустой, но вот идея: {random.choice(GENERIC_IDEAS)}", general


@bot.message_handler(func=lambda m: m.text == BTN_IDEA)
def send_idea(message):
    code, game, player = get_player(message)
    if not player or not game_started(message, game):
        return
    ward = game["players"][player["ward"]]
    text, picture = gift_idea(ward)
    # если коллажа под тему нет — показываем плашку «Идея подарка»
    send_pic(message.chat.id, picture or "idea", tag(game) + text + f"\nБюджет: {game['budget']}")


# ------------------------------------------------------------
#  АНОНИМНЫЙ ЧАТ
#  Бот пересылает сообщение от своего имени, поэтому получатель
#  не видит, кто именно его написал.
#  Можно отправлять текст, стикеры, фото, голосовые, гифки и видео.
# ------------------------------------------------------------

def relay(message, to_id, header, banner=True):
    """Передаёт сообщение получателю анонимно.
    Текст — с плашкой «Анонимка», всё остальное (стикер, фото, голосовое...) —
    копией без подписи «переслано от», чтобы не раскрыть отправителя."""
    if message.content_type == "text":
        send_pic(to_id, "message" if banner else None, f"{header}\n\n{message.text}")
    else:
        bot.send_message(to_id, header)
        bot.copy_message(to_id, message.chat.id, message.message_id)


@bot.message_handler(func=lambda m: m.text == BTN_TO_WARD)
def ask_msg_to_ward(message):
    code, game, player = get_player(message)
    if not player or not game_started(message, game):
        return
    msg = bot.send_message(message.chat.id,
                           f"{tag(game)}Напиши сообщение подопечному или пришли стикер, фото, голосовое 🎤\n"
                           "(он не узнает, что это ты)")
    bot.register_next_step_handler(msg, send_to_ward, code)


def send_to_ward(message, code):
    if is_cancel(message):
        bot.send_message(message.chat.id, "Отправка отменена.")
        return
    code, game, player = get_player(message, code)
    if not player:
        return
    relay(message, int(player["ward"]), f"{tag(game)}✉️ Сообщение от твоего Тайного Санты:")
    bot.send_message(message.chat.id, "Отправлено анонимно 🤫")


@bot.message_handler(func=lambda m: m.text == BTN_TO_SANTA)
def ask_msg_to_santa(message):
    code, game, player = get_player(message)
    if not player or not game_started(message, game):
        return
    msg = bot.send_message(message.chat.id,
                           f"{tag(game)}Напиши сообщение своему Санте или пришли стикер, фото, голосовое 🎤")
    bot.register_next_step_handler(msg, send_to_santa, code)


def send_to_santa(message, code):
    if is_cancel(message):
        bot.send_message(message.chat.id, "Отправка отменена.")
        return
    code, game, player = get_player(message, code)
    if not player:
        return
    santa_id = find_santa(game, str(message.from_user.id))
    relay(message, int(santa_id), f"{tag(game)}✉️ Сообщение от подопечного ({player['name']}):")
    bot.send_message(message.chat.id, "Отправлено твоему Санте 🎅")


# ------------------------------------------------------------
#  СТАТУС ПОДАРКА (кнопки под сообщением)
#  В кнопке хранится и статус, и код игры: "bought:K7M2QX"
# ------------------------------------------------------------

@bot.message_handler(func=lambda m: m.text == BTN_STATUS)
def ask_status(message):
    code, game, player = get_player(message)
    if not player or not game_started(message, game):
        return
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🛍 Купил(а)", callback_data=f"bought:{code}"),
           types.InlineKeyboardButton("🎀 Упаковал(а)", callback_data=f"packed:{code}"))
    kb.add(types.InlineKeyboardButton("🎉 Вручил(а)", callback_data=f"given:{code}"))
    bot.send_message(message.chat.id, f"{tag(game)}Что с подарком? Подопечный получит уведомление:",
                     reply_markup=kb)


@bot.callback_query_handler(func=lambda call: call.data.split(":")[0] in STATUS_TEXTS)
def set_status(call):
    uid = str(call.from_user.id)
    status, code = call.data.split(":")
    game = data["games"].get(code)
    if game is None or not game["started"] or uid not in game["players"]:
        bot.answer_callback_query(call.id, "Игра не найдена")
        return
    player = game["players"][uid]
    player["status"] = status
    save_data()
    send_pic(int(player["ward"]), status, tag(game) + STATUS_TEXTS[status])   # плашки bought / packed / given
    if status == "given":
        send_sticker(int(player["ward"]), "10_ny")
    bot.answer_callback_query(call.id, "Статус обновлён!")
    bot.send_message(call.message.chat.id, "Статус обновлён, подопечный в курсе ✅")


# ------------------------------------------------------------
#  ТАЙНИК: Санта прячет подарок, подопечный ищет
# ------------------------------------------------------------

@bot.message_handler(func=lambda m: m.text == BTN_HIDE)
def ask_place(message):
    code, game, player = get_player(message)
    if not player or not game_started(message, game):
        return
    msg = bot.send_message(message.chat.id,
                           f"{tag(game)}Где спрятан подарок? Можно написать прямо или загадкой 😉\n"
                           "Например: «Там, где все берут кофе перед парой, под третьим стулом»")
    bot.register_next_step_handler(msg, save_place, code)


def save_place(message, code):
    if is_cancel(message) or not message.text:
        bot.send_message(message.chat.id, "Ввод отменён. Подсказку нужно написать текстом.")
        return
    code, game, player = get_player(message, code)
    if not player:
        return
    player["place"] = message.text.strip()
    player["status"] = "hidden"
    save_data()
    send_pic(int(player["ward"]), "hidden",
             f"{tag(game)}📍 Твой Тайный Санта спрятал подарок!\nПодсказка, где искать:\n\n{player['place']}")
    send_sticker(int(player["ward"]), "05_where")
    bot.send_message(message.chat.id, "Подсказка отправлена подопечному 🕵️")


@bot.message_handler(func=lambda m: m.text == BTN_FIND)
def where_is_gift(message):
    code, game, player = get_player(message)
    if not player or not game_started(message, game):
        return
    santa = game["players"][find_santa(game, str(message.from_user.id))]
    if santa["place"]:
        send_pic(message.chat.id, "hidden", f"{tag(game)}🔍 Подсказка от Санты:\n\n{santa['place']}")
    else:
        bot.send_message(message.chat.id, f"{tag(game)}Санта ещё не спрятал подарок. Жди 🎁")


# ------------------------------------------------------------
#  ОТСЧЁТ И ПРЕДСКАЗАНИЕ
# ------------------------------------------------------------

@bot.message_handler(func=lambda m: m.text == BTN_COUNTDOWN)
def countdown(message):
    code, game, player = get_player(message)
    if not game:
        return
    exchange_day = datetime.strptime(game["date"], "%d.%m.%Y").date()
    days = (exchange_day - date.today()).days
    if days > 0:
        text = f"⏳ До обмена подарками осталось дней: {days} 🎄"
    elif days == 0:
        text = "🎉 Обмен подарками СЕГОДНЯ!"
    else:
        text = "Обмен подарками уже прошёл 🎁"
    send_pic(message.chat.id, "countdown", tag(game) + text)


# Какие предсказания человек уже видел: id -> множество (set) номеров.
# Храним только пока бот работает, в файл не сохраняем.
seen_predictions = {}


@bot.message_handler(func=lambda m: m.text == BTN_PREDICT)
def predict(message):
    uid = str(message.from_user.id)
    seen = seen_predictions.setdefault(uid, set())

    # Если человек уже видел все предсказания — начинаем заново
    if len(seen) == len(PREDICTIONS):
        seen.clear()

    # Цикл while: выбираем случайное предсказание, пока не попадётся новое
    number = random.randint(0, len(PREDICTIONS) - 1)
    while number in seen:
        number = random.randint(0, len(PREDICTIONS) - 1)
    seen.add(number)

    send_pic(message.chat.id, "predict", "🔮 " + PREDICTIONS[number])


@bot.message_handler(func=lambda m: m.text == BTN_MEME)
def meme(message):
    picture = random_picture("memes")
    if picture:
        with open(picture, "rb") as photo:
            bot.send_photo(message.chat.id, photo)
    else:
        send_sticker(message.chat.id, "01_hohoho")
        bot.send_message(message.chat.id, "Мемы ещё не завезли 🙈 Положите картинки в папку images/memes")


# ------------------------------------------------------------
#  ЗАПУСК
# ------------------------------------------------------------

if __name__ == "__main__":
    print("Бот запущен! Остановить: Ctrl+C (в Colab — кнопка ■)")
    bot.infinity_polling()
