import random
import sqlite3
import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType

# 🔑 ВСТАВЬ СВОЙ ТОКЕН НИЖЕ
token = "vk1.a.zKSIuRHY4ZBk-zm7tOsMeunGefeb4haVH3aUWnQg7F-_Lh-QR2PTZdjzThgrSWDSH6ezQVShGJUOyjVxHb4zrP7ZxBPQjJL71xUwtzaQTP2bINSLG_Fm1K5OU81d-dh9W3unQF25eZZFgwl3pOfW16T1yAMk9UxM3nvRfH_Kt2ePUNPkYRVMbb7x41CGjyXKOAckokgyy1V7ewLScnaPTg"

# Инициализация VK
vk = vk_api.VkApi(token=token)
vk_api_ = vk.get_api()
longpoll = VkLongPoll(vk)

# 📂 Подключаем базу данных (SQLite)
conn = sqlite3.connect("game.db")
cursor = conn.cursor()

# Создаём таблицу игроков, если её нет
cursor.execute('''
CREATE TABLE IF NOT EXISTS players (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    car_speed INTEGER,
    money INTEGER,
    races_won INTEGER
)
''')
conn.commit()

# ⚙️ Функции работы с игроками
def get_player(user_id, name):
    cursor.execute("SELECT * FROM players WHERE user_id = ?", (user_id,))
    player = cursor.fetchone()
    if not player:
        cursor.execute("INSERT INTO players (user_id, name, car_speed, money, races_won) VALUES (?, ?, ?, ?, ?)",
                       (user_id, name, 100, 500, 0))
        conn.commit()
        cursor.execute("SELECT * FROM players WHERE user_id = ?", (user_id,))
        player = cursor.fetchone()
    return player

def update_player(user_id, money_delta=0, wins_delta=0, speed_delta=0):
    cursor.execute('''
        UPDATE players
        SET money = money + ?,
            races_won = races_won + ?,
            car_speed = car_speed + ?
        WHERE user_id = ?
    ''', (money_delta, wins_delta, speed_delta, user_id))
    conn.commit()

# 📤 Отправка сообщений
def send_message(user_id, text):
    vk_api_.messages.send(user_id=user_id, message=text, random_id=random.randint(0, 999999))

print("✅ Бот запущен и ждёт сообщений...")

# 🔄 Основной цикл событий
for event in longpoll.listen():
    if event.type == VkEventType.MESSAGE_NEW and event.to_me:
        msg = event.text.lower().strip()
        user_id = event.user_id

        # Получаем или создаём игрока
        player = get_player(user_id, f"Игрок {user_id}")

        # Команда "гонка <сложность>"
        if msg.startswith("гонка"):
            try:
                parts = msg.split()
                if len(parts) < 2:
                    send_message(user_id, "❗ Используй формат: гонка <сложность трассы>")
                    continue

                difficulty = float(parts[1])
                speed = player[2]

                luck = random.uniform(0.8, 1.2)
                track = random.uniform(0.8, 1.2)
                result = speed * luck - difficulty * track

                if result > 0:
                    update_player(user_id, money_delta=100, wins_delta=1)
                    send_message(user_id, f"🏆 Победа!\n"
                                          f"Твоя скорость: {speed}\n"
                                          f"Награда: +100 💰")
                else:
                    update_player(user_id, money_delta=-50)
                    send_message(user_id, f"💨 Проигрыш...\n"
                                          f"Твоя скорость: {speed}\n"
                                          f"Штраф: -50 💰")

            except Exception as e:
                send_message(user_id, f"⚠️ Ошибка: {e}\nИспользуй: гонка <сложность>")

        # Команда "профиль"
        elif msg == "профиль":
            player = get_player(user_id, f"Игрок {user_id}")
            send_message(user_id,
                f"📄 Твой профиль:\n"
                f"🚗 Скорость авто: {player[2]}\n"
                f"💰 Баланс: {player[3]}\n"
                f"🏁 Побед: {player[4]}"
            )

        # Команда "топ"
        elif msg == "топ":
            cursor.execute("SELECT name, races_won FROM players ORDER BY races_won DESC LIMIT 5")
            top = cursor.fetchall()
            if top:
                text = "🏁 Топ-5 гонщиков:\n"
                for i, row in enumerate(top, 1):
                    text += f"{i}. {row[0]} — {row[1]} побед\n"
                send_message(user_id, text)
            else:
                send_message(user_id, "Пока нет гонщиков в рейтинге 🕶")

        # Иные команды
        # 💰 Команда "баланс"
        elif msg == "баланс":
            player = get_player(user_id, f"Игрок {user_id}")
            send_message(user_id, f"💳 На твоём счету: {player[3]} 💰")

        # 💵 Команда "работа" (рандомный доход)
        elif msg == "работа":
            earn = random.randint(50, 200)
            update_player(user_id, money_delta=earn)
            send_message(user_id, f"🧰 Ты подработал и получил {earn} 💰")

        # 💸 Команда "перевод <id> <сумма>"
        elif msg.startswith("перевод"):
            try:
                _, target_id, amount = msg.split()
                target_id = int(target_id)
                amount = int(amount)

                sender = get_player(user_id, f"Игрок {user_id}")
                if sender[3] < amount:
                    send_message(user_id, "❌ Недостаточно средств для перевода.")
                else:
                    update_player(user_id, money_delta=-amount)
                    get_player(target_id, f"Игрок {target_id}")
                    update_player(target_id, money_delta=amount)
                    send_message(user_id, f"✅ Перевод {amount} 💰 игроку {target_id} выполнен.")
                    send_message(target_id, f"📥 Тебе пришёл перевод {amount} 💰 от игрока {user_id}!")
            except:
                send_message(user_id, "Используй формат: перевод <id> <сумма>")

        else:
            send_message(user_id, "🚗 Команды:\n"
                                  "• гонка <сложность> — участвовать в гонке\n"
                                  "• профиль — посмотреть характеристики\n"
                                  "• топ — рейтинг лучших гонщиков")
conn.commit()
