    #Казик еба топовый @Alex_Macregar
import discord
from discord import app_commands
from discord.ext import commands
import sqlite3
import random
import asyncio
import datetime
from config import TOKEN

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

conn = sqlite3.connect('casino.db')
c = conn.cursor()
    #Казик еба топовый @Alex_Macregar
c.execute('''CREATE TABLE IF NOT EXISTS users
             (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 0)''')

c.execute('''CREATE TABLE IF NOT EXISTS stats
             (user_id INTEGER PRIMARY KEY, games_played INTEGER DEFAULT 0,
              wins INTEGER DEFAULT 0, losses INTEGER DEFAULT 0,
              biggest_win INTEGER DEFAULT 0, total_bet INTEGER DEFAULT 0)''')

c.execute('''CREATE TABLE IF NOT EXISTS daily_bonus
             (user_id INTEGER PRIMARY KEY, last_bonus TEXT, streak INTEGER DEFAULT 0)''')

c.execute('''CREATE TABLE IF NOT EXISTS work
             (user_id INTEGER PRIMARY KEY, last_work TEXT)''')

c.execute('''CREATE TABLE IF NOT EXISTS bank
             (user_id INTEGER PRIMARY KEY, deposit INTEGER DEFAULT 0, 
              deposit_time TEXT, interest_rate REAL)''')

c.execute('''CREATE TABLE IF NOT EXISTS inventory
             (user_id INTEGER, item_name TEXT, item_value INTEGER,
              item_rarity TEXT, FOREIGN KEY(user_id) REFERENCES users(user_id))''')

conn.commit()


def get_balance(user_id):
    c.execute('SELECT balance FROM users WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    if result:
        return result[0]
    else:
        c.execute('INSERT INTO users (user_id, balance) VALUES (?, ?)', (user_id, 0))
        conn.commit()
        return 0

def update_balance(user_id, amount):
    current = get_balance(user_id)
    new_balance = current + amount
    c.execute('UPDATE users SET balance = ? WHERE user_id = ?', (new_balance, user_id))
    conn.commit()
    return new_balance

def update_stats(user_id, won, bet, win_amount):
    c.execute('SELECT * FROM stats WHERE user_id = ?', (user_id,))
    stats = c.fetchone()
    
    if not stats:
        c.execute('INSERT INTO stats (user_id, games_played, wins, losses, biggest_win, total_bet) VALUES (?, 1, ?, ?, ?, ?)',
                  (user_id, 1 if won else 0, 0 if won else 1, win_amount if won and win_amount > bet else 0, bet))
    else:
        games = stats[1] + 1
        wins = stats[2] + (1 if won else 0)
        losses = stats[3] + (0 if won else 1)
        biggest = max(stats[4], win_amount if won else 0)
        total = stats[5] + bet
        
        c.execute('''UPDATE stats SET games_played = ?, wins = ?, losses = ?, 
                     biggest_win = ?, total_bet = ? WHERE user_id = ?''',
                  (games, wins, losses, biggest, total, user_id))
    
    conn.commit()
    #Казик еба топовый @Alex_Macregar
def is_admin():
    def predicate(interaction: discord.Interaction):
        return interaction.user.guild_permissions.administrator
    return app_commands.check(predicate)

@bot.event
async def on_ready():
    print(f'Бот {bot.user} запущен!')
    try:
        synced = await bot.tree.sync()
        print(f"Синхронизировано {len(synced)} команд")
    except Exception as e:
        print(f"Ошибка синхронизации: {e}")
    #Казик еба топовый @Alex_Macregar

@bot.tree.command(name="баланс", description="Показать баланс")
async def баланс(interaction: discord.Interaction, пользователь: discord.Member = None):
    if пользователь is None:
        пользователь = interaction.user
    bal = get_balance(пользователь.id)
    embed = discord.Embed(title="💰 Баланс", color=discord.Color.green())
    embed.add_field(name="Пользователь", value=пользователь.mention, inline=True)
    embed.add_field(name="Кредитов", value=f"**{bal}**", inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="выдать", description="Выдать кредиты пользователю (только админ)")
@app_commands.describe(пользователь="Кому выдать", сумма="Сумма кредитов")
@is_admin()
async def выдать(interaction: discord.Interaction, пользователь: discord.Member, сумма: int):
    if сумма <= 0:
        await interaction.response.send_message("❌ Сумма должна быть положительной!", ephemeral=True)
        return
    new_bal = update_balance(пользователь.id, сумма)
    embed = discord.Embed(title="✅ Выдача кредитов", color=discord.Color.green())
    embed.add_field(name="Пользователь", value=пользователь.mention, inline=True)
    embed.add_field(name="Сумма", value=f"+{сумма}", inline=True)
    embed.add_field(name="Новый баланс", value=f"**{new_bal}**", inline=False)
    await interaction.response.send_message(embed=embed)
    #Казик еба топовый @Alex_Macregar
@bot.tree.command(name="забрать", description="Забрать кредиты у пользователя (только админ)")
@app_commands.describe(пользователь="У кого забрать", сумма="Сумма кредитов")
@is_admin()
async def забрать(interaction: discord.Interaction, пользователь: discord.Member, сумма: int):
    if сумма <= 0:
        await interaction.response.send_message("❌ Сумма должна быть положительной!", ephemeral=True)
        return
    current = get_balance(пользователь.id)
    if current < сумма:
        await interaction.response.send_message(f"❌ У {пользователь.mention} недостаточно средств (баланс: {current})", ephemeral=True)
        return
    new_bal = update_balance(пользователь.id, -сумма)
    embed = discord.Embed(title="✅ Списание кредитов", color=discord.Color.red())
    embed.add_field(name="Пользователь", value=пользователь.mention, inline=True)
    embed.add_field(name="Сумма", value=f"-{сумма}", inline=True)
    embed.add_field(name="Новый баланс", value=f"**{new_bal}**", inline=False)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="работа", description="Поработай и получи зарплату (раз в 30 минут)")
async def работа(interaction: discord.Interaction):
    user_id = interaction.user.id
    now = datetime.datetime.now()
        #Казик еба топовый @Alex_Macregar
    c.execute('SELECT last_work FROM work WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    
    if result:
        last_work = datetime.datetime.fromisoformat(result[0])
        time_diff = now - last_work
        if time_diff.total_seconds() < 1800:  
            minutes_left = int((1800 - time_diff.total_seconds()) / 60)
            await interaction.response.send_message(f"⏰ Ты уже работал! Подожди еще {minutes_left} минут.", ephemeral=True)
            return
    
    salary = random.randint(50, 300)
    update_balance(user_id, salary)
    
    c.execute('INSERT OR REPLACE INTO work (user_id, last_work) VALUES (?, ?)',
              (user_id, now.isoformat()))
    conn.commit()
    
    events = [
        "📦 Разгружал грузовики",
        "💻 Писал код", 
        "☕ Разносил кофе",
        "📞 Отвечал на звонки",
        "🧹 Убирал офис",
        "🛒 Работал кассиром",
        "🍕 Развозил пиццу",
        "🎓 Учил студентов"
    ]    #Казик еба топовый @Alex_Macregar
    
    embed = discord.Embed(title="💼 Работа", color=discord.Color.blue())
    embed.add_field(name="Должность", value=random.choice(events), inline=False)
    embed.add_field(name="Зарплата", value=f"+{salary} кредитов", inline=True)
    embed.add_field(name="Баланс", value=f"**{get_balance(user_id)}**", inline=True)
    
    await interaction.response.send_message(embed=embed)


case_images = [
    "https://i.ibb.co/5tt8DFk/images-2.jpg",
    "https://i.ibb.co/N6M6V4k4/frame-1-1.png",
    "https://i.ibb.co/Q3NMTQj7/IMG-1870-1200x810.jpg",
    "https://i.ibb.co/VpcfHB4f/images-1.jpg",
    "https://i.ibb.co/7dDPvLG6/images.jpg",
    "https://i.ibb.co/0jmK4f3b/2992880-4-1.jpg",
    "https://i.ibb.co/LDrhXDpJ/4c848279463b6866686b1c2c89784eb6.jpg",
    "https://i.ibb.co/jvyBBFQv/Container-01-KMJ.jpg",
    "https://i.ibb.co/N6wYGnGb/container.jpg",
    "https://i.ibb.co/cX6vqzfb/5-2.jpg"
]

case_countries = {
    "дешевый": ["Китай", "Вьетнам", "Бангладеш", "Индия", "Пакистан", "Индонезия", "Филиппины", "Таиланд", "Малайзия", "Шри-Ланка"],
    "средний": ["Россия", "Турция", "Польша", "Бразилия", "Мексика", "Аргентина", "Чили", "ЮАР", "Египет", "Саудовская Аравия"],
    "дорогой": ["США", "Германия", "Япония", "Франция", "Италия", "Англия", "Канада", "Австралия", "Швейцария", "ОАЭ"]
}

case_names = {
    "дешевый": [
        "📦 Ржавый контейнер", "🧰 Потертый ящик", "📭 Посылка эконом",
        "🎁 Складская находка", "📦 Гуманитарка", "🧺 Блошиный рынок",
        "📦 Эконом-вариант", "🎁 Секонд-хенд", "📦 Распродажа", "🧰 Гаражка"
    ],
    "средний": [
        "💼 Дипломат", "🧳 Чемодан", "📦 Брендовая упаковка",
        "🎁 Подарочный набор", "💎 Лимитка", "📦 Премиум посылка",
        "🧰 Инструменты", "🎁 Корпоратив", "📦 Конфискат",
        "💼 Бизнес-кейс"
    ],    #Казик еба топовый @Alex_Macregar
    "дорогой": [
        "👑 Королевский ларец", "💎 Сейф", "🏺 Древний сундук",
        "🎁 Золотой контейнер", "💼 Кейс миллионера", "🏦 Банковская ячейка",
        "👑 Императорский", "💎 Элитный", "🏺 Сокровищница",
        "🎁 Подарок олигарха"
    ]
}

case_items = {
    "дешевый": [
        {"name": "🧦 Носки с дырой", "min": 1, "max": 50, "emoji": "🧦"},
        {"name": "🧦 Рваные носки", "min": 1, "max": 40, "emoji": "🧦"},
        {"name": "🧦 Один носок", "min": 1, "max": 20, "emoji": "🧦"},
        {"name": "🍔 Засохший бургер", "min": 5, "max": 100, "emoji": "🍔"},
        {"name": "🍔 Просроченный бургер", "min": 10, "max": 80, "emoji": "🍔"},
        {"name": "🍔 Бургер вчерашний", "min": 20, "max": 150, "emoji": "🍔"},
        {"name": "✏️ Сломанный карандаш", "min": 1, "max": 30, "emoji": "✏️"},
        {"name": "✏️ Грызеный карандаш", "min": 1, "max": 25, "emoji": "✏️"},
        {"name": "✏️ Поломанная ручка", "min": 1, "max": 20, "emoji": "✏️"},
        {"name": "🧷 Ржавая скрепка", "min": 1, "max": 20, "emoji": "🧷"},
        {"name": "🧷 Гнутая скрепка", "min": 1, "max": 15, "emoji": "🧷"},
        {"name": "🧷 Скрепка-закладка", "min": 5, "max": 50, "emoji": "🧷"},
        {"name": "🥫 Консерва 1998", "min": 50, "max": 200, "emoji": "🥫"},
        {"name": "🥫 Консерва 2000", "min": 40, "max": 180, "emoji": "🥫"},
        {"name": "🥫 Консерва СССР", "min": 100, "max": 500, "emoji": "🥫"},
        {"name": "🧻 Туалетная бумага", "min": 10, "max": 150, "emoji": "🧻"},
        {"name": "🧻 Рулон без втулки", "min": 5, "max": 80, "emoji": "🧻"},
        {"name": "🧻 Цветная бумага", "min": 20, "max": 200, "emoji": "🧻"},
        {"name": "📼 Кассета VHS", "min": 30, "max": 300, "emoji": "📼"},
        {"name": "📼 Кассета с фильмом", "min": 50, "max": 400, "emoji": "📼"},
        {"name": "📼 Бобинный магнитофон", "min": 100, "max": 800, "emoji": "📼"},
        {"name": "💿 Диск с Windows 95", "min": 40, "max": 400, "emoji": "💿"},
        {"name": "💿 Диск с игрой", "min": 50, "max": 500, "emoji": "💿"},
        {"name": "💿 CD-R болванка", "min": 10, "max": 100, "emoji": "💿"},
        {"name": "📱 Кнопочный телефон", "min": 100, "max": 1000, "emoji": "📱"},
        {"name": "📱 Siemens", "min": 150, "max": 800, "emoji": "📱"},
        {"name": "📱 Nokia 3310", "min": 200, "max": 1500, "emoji": "📱"},
        {"name": "🎮 Денди", "min": 200, "max": 2000, "emoji": "🎮"},
        {"name": "🎮 Сега", "min": 300, "max": 2500, "emoji": "🎮"},
        {"name": "🎮 Тетрис", "min": 100, "max": 600, "emoji": "🎮"},
        {"name": "📻 Радио", "min": 50, "max": 500, "emoji": "📻"},
        {"name": "📻 Транзистор", "min": 30, "max": 400, "emoji": "📻"},
        {"name": "📚 Коллекция книг", "min": 5000, "max": 8500, "emoji": "📚"},
        {"name": "🎨 Картина неизвестного", "min": 6000, "max": 10000, "emoji": "🎨"},
        {"name": "🏺 Старинная ваза", "min": 5500, "max": 9000, "emoji": "🏺"},
        {"name": "💰 Монета 1924 года", "min": 5000, "max": 8000, "emoji": "💰"},
        {"name": "📷 Пленочный Зенит", "min": 5500, "max": 8500, "emoji": "📷"},
        {"name": "📻 Радиола", "min": 5000, "max": 8000, "emoji": "📻"},
        {"name": "📻 Приемник", "min": 80, "max": 600, "emoji": "📻"},
        {"name": "🎰 Однорукий бандит", "min": 300, "max": 3000, "emoji": "🎰"},
        {"name": "🪼 Дилдак сергея", "min": 1000, "max": 1500, "emoji": "🪼"},
        {"name": "📺 Ламповый телевизор", "min": 150, "max": 1500, "emoji": "📺"},
        {"name": "📺 Телевизор Рубин", "min": 200, "max": 2000, "emoji": "📺"},
        {"name": "🧮 Счеты", "min": 10, "max": 100, "emoji": "🧮"},
        {"name": "🧮 Калькулятор", "min": 50, "max": 300, "emoji": "🧮"},
        {"name": "📠 Факс", "min": 80, "max": 800, "emoji": "📠"},
        {"name": "☎️ Дисковый телефон", "min": 40, "max": 400, "emoji": "☎️"}
    ],
    "средний": [
        {"name": "⌚ Электронные часы", "min": 1000, "max": 5000, "emoji": "⌚"},
        {"name": "⌚ Casio", "min": 2000, "max": 7000, "emoji": "⌚"},
        {"name": "⌚ G-Shock", "min": 3000, "max": 10000, "emoji": "⌚"},
        {"name": "🎧 Наушники Sony", "min": 2000, "max": 8000, "emoji": "🎧"},
        {"name": "🎧 Наушники JBL", "min": 1500, "max": 6000, "emoji": "🎧"},
        {"name": "🎧 Наушники AirPods", "min": 5000, "max": 15000, "emoji": "🎧"},
        {"name": "📸 Цифровой фотоаппарат", "min": 3000, "max": 15000, "emoji": "📸"},
        {"name": "📸 Мыльница Canon", "min": 4000, "max": 12000, "emoji": "📸"},
        {"name": "📸 Зеркалка Nikon", "min": 8000, "max": 25000, "emoji": "📸"},
        {"name": "💻 Ноутбук", "min": 5000, "max": 30000, "emoji": "💻"},
        {"name": "💻 Нетбук", "min": 3000, "max": 15000, "emoji": "💻"},
        {"name": "💻 MacBook", "min": 15000, "max": 50000, "emoji": "💻"},
        {"name": "📱 IPhone 8", "min": 10000, "max": 40000, "emoji": "📱"},
        {"name": "📱 Samsung Galaxy", "min": 8000, "max": 35000, "emoji": "📱"},
        {"name": "📱 Xiaomi", "min": 5000, "max": 20000, "emoji": "📱"},
        {"name": "🎸 Электрогитара", "min": 8000, "max": 35000, "emoji": "🎸"},
        {"name": "🎸 Акустическая гитара", "min": 5000, "max": 20000, "emoji": "🎸"},
        {"name": "🎸 Бас-гитара", "min": 7000, "max": 30000, "emoji": "🎸"},
        {"name": "⌨ Механическая клавиатура", "min": 2000, "max": 10000, "emoji": "⌨"},
        {"name": "⌨ Игровая клавиатура", "min": 3000, "max": 12000, "emoji": "⌨"},
        {"name": "⌨ Беспроводная клавиатура", "min": 1000, "max": 5000, "emoji": "⌨"},
        {"name": "🖥 Моноблок", "min": 15000, "max": 50000, "emoji": "🖥"},
        {"name": "🖥 Монитор 24\"", "min": 5000, "max": 20000, "emoji": "🖥"},
        {"name": "🖥 Монитор 27\"", "min": 8000, "max": 30000, "emoji": "🖥"},
        {"name": "🎮 PlayStation 4", "min": 15000, "max": 45000, "emoji": "🎮"},
        {"name": "🎮 Xbox One", "min": 14000, "max": 40000, "emoji": "🎮"},
        {"name": "🎮 Nintendo Switch", "min": 12000, "max": 35000, "emoji": "🎮"},
        {"name": "🕶 VR очки", "min": 10000, "max": 40000, "emoji": "🕶"},
        {"name": "🕶 Oculus Quest", "min": 15000, "max": 50000, "emoji": "🕶"},
        {"name": "🕶 PlayStation VR", "min": 12000, "max": 45000, "emoji": "🕶"},
        {"name": "🎚 Микшерный пульт", "min": 5000, "max": 25000, "emoji": "🎚"},
        {"name": "🎚 Звуковая карта", "min": 3000, "max": 15000, "emoji": "🎚"},
        {"name": "🎤 Микрофон", "min": 2000, "max": 10000, "emoji": "🎤"},
        {"name": "🎤 Shure", "min": 5000, "max": 20000, "emoji": "🎤"},
        {"name": "🎹 Синтезатор", "min": 10000, "max": 40000, "emoji": "🎹"},
        {"name": "🎹 MIDI-клавиатура", "min": 3000, "max": 15000, "emoji": "🎹"},
        {"name": "🖨 3D-принтер", "min": 15000, "max": 60000, "emoji": "🖨"},
        {"name": "🖨 Лазерный принтер", "min": 5000, "max": 20000, "emoji": "🖨"},
        {"name": "📡 Спутниковая тарелка", "min": 3000, "max": 12000, "emoji": "📡"},
        {"name": "📡 Роутер", "min": 1000, "max": 5000, "emoji": "📡"}
    ],    #Казик еба топовый @Alex_Macregar
    "дорогой": [
        {"name": "🏠 Домик в деревне", "min": 50000, "max": 150000, "emoji": "🏠"},
        {"name": "🏠 Квартира студия", "min": 100000, "max": 250000, "emoji": "🏠"},
        {"name": "🏠 Загородный дом", "min": 150000, "max": 400000, "emoji": "🏠"},
        {"name": "🚗 Лада Веста", "min": 100000, "max": 300000, "emoji": "🚗"},
        {"name": "🚗 Toyota Camry", "min": 200000, "max": 500000, "emoji": "🚗"},
        {"name": "🚗 BMW X5", "min": 300000, "max": 700000, "emoji": "🚗"},
        {"name": "⌚ Rolex", "min": 50000, "max": 200000, "emoji": "⌚"},
        {"name": "⌚ Patek Philippe", "min": 200000, "max": 600000, "emoji": "⌚"},
        {"name": "⌚ Audemars Piguet", "min": 150000, "max": 500000, "emoji": "⌚"},
        {"name": "💎 Бриллиант 2 карата", "min": 80000, "max": 250000, "emoji": "💎"},
        {"name": "💎 Бриллиант 5 карат", "min": 200000, "max": 600000, "emoji": "💎"},
        {"name": "💎 Сапфир", "min": 100000, "max": 350000, "emoji": "💎"},
        {"name": "🎨 Картина Айвазовского", "min": 150000, "max": 400000, "emoji": "🎨"},
        {"name": "🎨 Картина Репина", "min": 200000, "max": 500000, "emoji": "🎨"},
        {"name": "🎨 Картина Шишкина", "min": 180000, "max": 450000, "emoji": "🎨"},
        {"name": "🏺 Античная ваза", "min": 100000, "max": 350000, "emoji": "🏺"},
        {"name": "🏺 Греческая амфора", "min": 150000, "max": 400000, "emoji": "🏺"},
        {"name": "🏺 Римская статуэтка", "min": 120000, "max": 380000, "emoji": "🏺"},
        {"name": "🚁 Квадрокоптер DJI", "min": 50000, "max": 150000, "emoji": "🚁"},
        {"name": "🚁 Профессиональный дрон", "min": 80000, "max": 200000, "emoji": "🚁"},
        {"name": "🚁 FPV-дрон", "min": 40000, "max": 120000, "emoji": "🚁"},
        {"name": "🏎 Porsche Cayenne", "min": 300000, "max": 600000, "emoji": "🏎"},
        {"name": "🏎 Ferrari", "min": 400000, "max": 1000000, "emoji": "🏎"},
        {"name": "🏎 Lamborghini", "min": 500000, "max": 1200000, "emoji": "🏎"},
        {"name": "🛥 Катер", "min": 200000, "max": 500000, "emoji": "🛥"},
        {"name": "🛥 Моторная лодка", "min": 150000, "max": 400000, "emoji": "🛥"},
        {"name": "🛥 Гидроцикл", "min": 100000, "max": 300000, "emoji": "🛥"},
        {"name": "🏝 Участок земли", "min": 250000, "max": 700000, "emoji": "🏝"},
        {"name": "🏝 Земля у моря", "min": 350000, "max": 900000, "emoji": "🏝"},
        {"name": "🏝 Остров", "min": 500000, "max": 2000000, "emoji": "🏝"},
        {"name": "🏛 Особняк", "min": 400000, "max": 1000000, "emoji": "🏛"},
        {"name": "🏛 Вилла", "min": 600000, "max": 1500000, "emoji": "🏛"},
        {"name": "🏛 Пентхаус", "min": 500000, "max": 1200000, "emoji": "🏛"},
        {"name": "🚤 Яхта", "min": 350000, "max": 900000, "emoji": "🚤"},
        {"name": "🚤 Суперяхта", "min": 800000, "max": 2000000, "emoji": "🚤"},
        {"name": "✈️ Личный самолет", "min": 500000, "max": 1500000, "emoji": "✈️"},
        {"name": "✈️ Бизнес-джет", "min": 700000, "max": 2000000, "emoji": "✈️"},
        {"name": "🚁 Вертолет", "min": 500000, "max": 1500000, "emoji": "🚁"},
        {"name": "💎 Изумруд 10 карат", "min": 250000, "max": 700000, "emoji": "💎"},
        {"name": "🏰 Замок в Шотландии", "min": 600000, "max": 2000000, "emoji": "🏰"}
    ]
}

last_case_update = datetime.datetime.now()
available_cases = {
    "дешевый": [],
    "средний": [],
    "дорогой": []
}

purchased_cases = {
    "дешевый": [],
    "средний": [],
    "дорогой": []
}

def update_cases():
    """Обновляет список доступных кейсов (10 в каждой категории)"""
    global available_cases, last_case_update, purchased_cases
    now = datetime.datetime.now()
    
    if not available_cases["дешевый"] or (now - last_case_update).total_seconds() > 1800:
        for category in ["дешевый", "средний", "дорогой"]:
            available_cases[category] = []
            names = case_names[category]
            countries = case_countries[category]
            
            for i in range(10):
                if category == "дешевый":
                    price = random.randint(1000, 50000)
                    min_return = int(price * 0.3)
                    max_return = 50000
                    chance_text = "⚠️ **30%** уйти в минус\n📈 Макс: 50к"
                elif category == "средний":
                    price = random.randint(60000, 120000)
                    min_return = int(price * 0.4)
                    max_return = 120000
                    chance_text = "⚖️ **40%** окупиться\n📈 Макс: 120к"
                else:
                    price = random.randint(200000, 800000)
                    min_return = int(price * 0.5)
                    max_return = 800000
                    chance_text = "🎯 **50%** большой выигрыш\n📈 Макс: 800к"
                
                image = random.choice(case_images)
                    #Казик еба топовый @Alex_Macregar
                available_cases[category].append({
                    "id": i,
                    "name": names[i],
                    "price": price,
                    "image": image,
                    "country": random.choice(countries),
                    "chance_text": chance_text,
                    "min_return": min_return,
                    "max_return": max_return,
                    "is_available": True
                })
            
            purchased_cases[category] = []
        
        last_case_update = now
        return True
    return False

@bot.tree.command(name="кейсы", description="Открыть магазин кейсов")
async def кейсы(interaction: discord.Interaction):
    update_cases()
    
    cheap_available = 10 - len(purchased_cases["дешевый"])
    medium_available = 10 - len(purchased_cases["средний"])
    expensive_available = 10 - len(purchased_cases["дорогой"])
    
    embed = discord.Embed(
        title="🎁 **МАГАЗИН КЕЙСОВ**",
        description="```Выбери категорию кейсов для просмотра```",
        color=discord.Color.gold()
    )
    
    embed.add_field(name="🥉 **ДЕШЕВЫЕ**", value=f"💰 1к - 50к\n🌏 Азия\n📦 {cheap_available}/10 доступно", inline=True)
    embed.add_field(name="🥈 **СРЕДНИЕ**", value=f"💰 60к - 120к\n🌍 Европа/Азия\n📦 {medium_available}/10 доступно", inline=True)
    embed.add_field(name="🥇 **ДОРОГИЕ**", value=f"💰 200к - 800к\n🌎 США/Европа\n📦 {expensive_available}/10 доступно", inline=True)
    
    embed.set_footer(text=f"🔄 Обновляются каждые 30 минут • Следующее обновление через {get_time_to_update()}")
    
    view = CaseMainMenuView()
    await interaction.response.send_message(embed=embed, view=view)

class CaseMainMenuView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)
    
    @discord.ui.button(label="🥉 Дешевые кейсы", style=discord.ButtonStyle.gray, emoji="📦", row=0)
    async def cheap_cases(self, interaction: discord.Interaction, button: discord.ui.Button):
        available = 10 - len(purchased_cases["дешевый"])
        if available == 0:
            await interaction.response.send_message(f"❌ Все дешевые кейсы уже раскупили! Следующее обновление через {get_time_to_update()}", ephemeral=True)
            return
        await show_case_category(interaction, "дешевый", 0)
    
    @discord.ui.button(label="🥈 Средние кейсы", style=discord.ButtonStyle.blurple, emoji="💼", row=0)
    async def medium_cases(self, interaction: discord.Interaction, button: discord.ui.Button):
        available = 10 - len(purchased_cases["средний"])
        if available == 0:
            await interaction.response.send_message(f"❌ Все средние кейсы уже раскупили! Следующее обновление через {get_time_to_update()}", ephemeral=True)
            return
        await show_case_category(interaction, "средний", 0)
    
    @discord.ui.button(label="🥇 Дорогие кейсы", style=discord.ButtonStyle.red, emoji="👑", row=0)
    async def expensive_cases(self, interaction: discord.Interaction, button: discord.ui.Button):
        available = 10 - len(purchased_cases["дорогой"])
        if available == 0:
            await interaction.response.send_message(f"❌ Все дорогие кейсы уже раскупили! Следующее обновление через {get_time_to_update()}", ephemeral=True)
            return
        await show_case_category(interaction, "дорогой", 0)
    
    @discord.ui.button(label="🔄 Обновить", style=discord.ButtonStyle.green, emoji="🔄", row=1)
    async def refresh_cases(self, interaction: discord.Interaction, button: discord.ui.Button):
        update_cases()
        
        cheap_available = 10 - len(purchased_cases["дешевый"])
        medium_available = 10 - len(purchased_cases["средний"])
        expensive_available = 10 - len(purchased_cases["дорогой"])
        
        embed = discord.Embed(
            title="🎁 **МАГАЗИН КЕЙСОВ**",
            description="```Выбери категорию кейсов для просмотра```",
            color=discord.Color.gold()
        )
        
        embed.add_field(name="🥉 **ДЕШЕВЫЕ**", value=f"💰 1к - 50к\n🌏 Азия\n📦 {cheap_available}/10 доступно", inline=True)
        embed.add_field(name="🥈 **СРЕДНИЕ**", value=f"💰 60к - 120к\n🌍 Европа/Азия\n📦 {medium_available}/10 доступно", inline=True)
        embed.add_field(name="🥇 **ДОРОГИЕ**", value=f"💰 200к - 800к\n🌎 США/Европа\n📦 {expensive_available}/10 доступно", inline=True)
        
        embed.set_footer(text=f"🔄 Обновляются каждые 30 минут • Следующее обновление через {get_time_to_update()}")
        
        await interaction.response.edit_message(embed=embed, view=self)

async def show_case_category(interaction: discord.Interaction, category: str, case_index: int):
    """Показывает конкретный кейс из категории с навигацией"""
    cases = available_cases[category]

    if case_index in purchased_cases[category]:
        embed = discord.Embed(
            title=f"❌ КЕЙС #{case_index + 1} УЖЕ КУПЛЕН",
            description=f"```Этот кейс уже кто-то купил!```",
            color=discord.Color.red()
        )
        embed.add_field(name="⏳ **Вернется через**", value=f"```{get_time_to_update()}```", inline=False)
        embed.set_footer(text=f"Кейс {case_index + 1} из 10 • Обновление через {get_time_to_update()}")
        
        view = CaseNavigationView(category, case_index, cases, show_buy_button=False)
        await interaction.response.edit_message(embed=embed, view=view)
        return
    
    case = cases[case_index]
    
    if not case.get("is_available", True):
        embed = discord.Embed(
            title=f"❌ КЕЙС #{case_index + 1} НЕДОСТУПЕН",
            description=f"```Этот кейс временно недоступен```",
            color=discord.Color.red()
        )
        view = CaseNavigationView(category, case_index, cases, show_buy_button=False)
        await interaction.response.edit_message(embed=embed, view=view)
        return
        #Казик еба топовый @Alex_Macregar
    category_names = {
        "дешевый": "🥉 ДЕШЕВЫЙ КЕЙС",
        "средний": "🥈 СРЕДНИЙ КЕЙС",
        "дорогой": "🥇 ДОРОГОЙ КЕЙС"
    }
    
    embed = discord.Embed(
        title=f"{category_names[category]} #{case_index + 1}",
        description=f"```{case['name']}```",
        color=discord.Color.gold() if category == "дорогой" else discord.Color.blue() if category == "средний" else discord.Color.light_gray()
    )
    
    embed.add_field(name="🌏 **Страна**", value=f"```{case['country']}```", inline=True)
    embed.add_field(name="💰 **Цена**", value=f"```{case['price']:,} кредитов```".replace(",", " "), inline=True)
    embed.add_field(name="📊 **Шансы**", value=f"```{case['chance_text']}```", inline=False)
    embed.add_field(name="📦 **Пример лута**", value=get_random_items_preview(category), inline=False)
    embed.set_image(url=case['image'])
    embed.set_footer(text=f"Кейс {case_index + 1} из 10 • Доступно: {10 - len(purchased_cases[category])} • Обновление через {get_time_to_update()}")
    
    view = CaseNavigationView(category, case_index, cases, show_buy_button=True)
    await interaction.response.edit_message(embed=embed, view=view)

def get_random_items_preview(category):
    """Показывает 3 случайных предмета из категории"""
    items = random.sample(case_items[category], 3)
    preview = ""
    for item in items:
        value = random.randint(item["min"], item["max"])
        preview += f"{item['emoji']} {item['name']} — {value}💰\n"
    return preview

def get_time_to_update():
    """Возвращает время до обновления"""
    now = datetime.datetime.now()
    time_diff = now - last_case_update
    seconds_passed = time_diff.total_seconds()
    
    if seconds_passed >= 1800:
        return "сейчас"
    else:
        minutes_left = int((1800 - seconds_passed) / 60)
        seconds_left = int((1800 - seconds_passed) % 60)
        return f"{minutes_left} мин {seconds_left} сек"

class CaseNavigationView(discord.ui.View):
    def __init__(self, category: str, current_index: int, cases: list, show_buy_button: bool = True):
        super().__init__(timeout=60)
        self.category = category
        self.current_index = current_index
        self.cases = cases
        
        if current_index > 0:
            self.add_item(NavigationButton("◀️ Назад", "prev", category, current_index))
        else:
            self.add_item(NavigationButton("◀️ Назад", "prev", category, current_index, disabled=True))
        
        self.add_item(MenuButton())
        
        if show_buy_button and current_index not in purchased_cases[category]:
            self.add_item(BuyButton(category, current_index, cases[current_index]))
        
        if current_index < len(cases) - 1:
            self.add_item(NavigationButton("Вперед ▶️", "next", category, current_index))
        else:
            self.add_item(NavigationButton("Вперед ▶️", "next", category, current_index, disabled=True))

class NavigationButton(discord.ui.Button):
    def __init__(self, label: str, direction: str, category: str, current_index: int, disabled: bool = False):
        super().__init__(label=label, style=discord.ButtonStyle.secondary, disabled=disabled)
        self.direction = direction
        self.category = category
        self.current_index = current_index
    
    async def callback(self, interaction: discord.Interaction):
        if self.direction == "prev":
            new_index = self.current_index - 1
        else:
            new_index = self.current_index + 1
        
        await show_case_category(interaction, self.category, new_index)

class MenuButton(discord.ui.Button):
    def __init__(self):
        super().__init__(label="🏠 В меню", style=discord.ButtonStyle.green)
    
    async def callback(self, interaction: discord.Interaction):
        cheap_available = 10 - len(purchased_cases["дешевый"])
        medium_available = 10 - len(purchased_cases["средний"])
        expensive_available = 10 - len(purchased_cases["дорогой"])
        
        embed = discord.Embed(
            title="🎁 **МАГАЗИН КЕЙСОВ**",
            description="```Выбери категорию кейсов для просмотра```",
            color=discord.Color.gold()
        )
        
        embed.add_field(name="🥉 **ДЕШЕВЫЕ**", value=f"💰 1к - 50к\n🌏 Азия\n📦 {cheap_available}/10 доступно", inline=True)
        embed.add_field(name="🥈 **СРЕДНИЕ**", value=f"💰 60к - 120к\n🌍 Европа/Азия\n📦 {medium_available}/10 доступно", inline=True)
        embed.add_field(name="🥇 **ДОРОГИЕ**", value=f"💰 200к - 800к\n🌎 США/Европа\n📦 {expensive_available}/10 доступно", inline=True)
        
        embed.set_footer(text=f"🔄 Обновляются каждые 30 минут • Следующее обновление через {get_time_to_update()}")
        
        view = CaseMainMenuView()
        await interaction.response.edit_message(embed=embed, view=view)

class BuyButton(discord.ui.Button):
    def __init__(self, category: str, case_index: int, case_data: dict):
        super().__init__(label="💎 Купить кейс", style=discord.ButtonStyle.red, emoji="💰")
        self.category = category
        self.case_index = case_index
        self.case_data = case_data
    
    async def callback(self, interaction: discord.Interaction):
        user_id = interaction.user.id
        balance = get_balance(user_id)
        price = self.case_data["price"]
        
        if self.case_index in purchased_cases[self.category]:
            await interaction.response.send_message(f"❌ Этот кейс уже кто-то купил!", ephemeral=True)
            return
        
        if balance < price:
            await interaction.response.send_message(f"❌ Недостаточно средств! Нужно: {price}💰", ephemeral=True)
            return
        
        view = ConfirmBuyView(self.category, self.case_index, self.case_data)
        await interaction.response.send_message(
            f"❓ Ты действительно хочешь купить **{self.case_data['name']}** за **{price}💰**?",
            view=view,
            ephemeral=True
        )

class ConfirmBuyView(discord.ui.View):
    def __init__(self, category: str, case_index: int, case_data: dict):
        super().__init__(timeout=30)
        self.category = category
        self.case_index = case_index
        self.case_data = case_data
    
    @discord.ui.button(label="✅ Да, купить", style=discord.ButtonStyle.green)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.case_index in purchased_cases[self.category]:
            await interaction.response.edit_message(content="❌ Кейс уже купили!", view=None)
            return
        
        purchased_cases[self.category].append(self.case_index)
        available_cases[self.category][self.case_index]["is_available"] = False
        
        await open_case(interaction, self.category, self.case_data)
        #Казик еба топовый @Alex_Macregar
    @discord.ui.button(label="❌ Нет, отмена", style=discord.ButtonStyle.red)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="❌ Покупка отменена", view=None)

async def open_case(interaction: discord.Interaction, category: str, case_data: dict):
    """Открывает кейс и генерирует предметы"""
    user_id = interaction.user.id
    price = case_data["price"]
    
    update_balance(user_id, -price)
    
    items_list = []
    total_value = 0
    
    bonus_multiplier = 1.0
    if category == "дешевый":
        bonus_multiplier = random.uniform(1.2, 1.9)  
    
    for _ in range(10):
        item_template = random.choice(case_items[category])
        item_value = random.randint(item_template["min"], item_template["max"])
        
        if category == "дешевый":
            item_value = int(item_value * bonus_multiplier)
        
        if category == "дешевый":
            if item_value <= item_template["min"] * 1.1:
                rarity = "⬛ Обычный"
            elif item_value <= item_template["min"] * 1.5:
                rarity = "🟦 Необычный"
            elif item_value <= item_template["min"] * 2.5:
                rarity = "🟪 Редкий"
            elif item_value <= item_template["min"] * 4:
                rarity = "🟠 Легендарный"
            else:
                rarity = "🔴 Мифический"
        else:
            if item_value <= item_template["min"] * 1.3:
                rarity = "⬛ Обычный"
            elif item_value <= item_template["min"] * 2:
                rarity = "🟦 Необычный"
            elif item_value <= item_template["min"] * 4:
                rarity = "🟪 Редкий"
            elif item_value <= item_template["min"] * 8:
                rarity = "🟠 Легендарный"
            else:
                rarity = "🔴 Мифический"
        
        items_list.append({
            "name": item_template["name"],
            "value": item_value,
            "rarity": rarity,
            "emoji": item_template["emoji"]
        })
        total_value += item_value

        c.execute('INSERT INTO inventory (user_id, item_name, item_value, item_rarity) VALUES (?, ?, ?, ?)',
                  (user_id, item_template["name"], item_value, rarity))
        conn.commit()
    
    if category == "дешевый":
        profit = total_value - price
        if profit < -5000:
            bonus_item = random.choice(case_items[category])
            bonus_value = random.randint(int(bonus_item["min"] * 3), bonus_item["max"])
            items_list.append({
                "name": f"🎁 БОНУС! {bonus_item['name']}",
                "value": bonus_value,
                "rarity": "🎁 КОМПЕНСАЦИЯ",
                "emoji": "🎁"
            })
            total_value += bonus_value
            
            c.execute('INSERT INTO inventory (user_id, item_name, item_value, item_rarity) VALUES (?, ?, ?, ?)',
                      (user_id, f"🎁 БОНУС! {bonus_item['name']}", bonus_value, "🎁 КОМПЕНСАЦИЯ"))
            conn.commit()
            
    profit = total_value - price 
    
    update_balance(user_id, profit)
    new_balance = get_balance(user_id)

    sorted_items = sorted(items_list, key=lambda x: x["value"], reverse=True)

    embed = discord.Embed(
        title=f"🎁 **ОТКРЫТИЕ КЕЙСА**",
        description=f"```{case_data['name']}```",
        color=discord.Color.green() if profit >= 0 else discord.Color.red()
    )
    
    embed.add_field(name="🌏 Страна", value=case_data["country"], inline=True)
    embed.add_field(name="💰 Цена кейса", value=f"{price:,}💰".replace(",", " "), inline=True)

    items_text = ""
    for item in sorted_items[:5]:
        items_text += f"{item['emoji']} **{item['name']}** — {item['value']}💰 *({item['rarity']})*\n"
    
    embed.add_field(name="📦 **ЛУЧШИЕ ПРЕДМЕТЫ**", value=items_text, inline=False)

    embed.add_field(name="💰 Общая стоимость", value=f"**{total_value:,}💰**".replace(",", " "), inline=True)
    embed.add_field(name="📊 Прибыль", value=f"{'+' if profit >= 0 else ''}{profit:,}💰".replace(",", " "), inline=True)
    embed.add_field(name="💳 Новый баланс", value=f"**{new_balance:,}💰**".replace(",", " "), inline=False)

    rarities = {}
    for item in items_list:
        rarities[item['rarity']] = rarities.get(item['rarity'], 0) + 1
    
    stats_text = ""
    for rarity, count in rarities.items():
        stats_text += f"{rarity}: {count}шт "
    
    embed.add_field(name="📊 Редкости", value=stats_text, inline=False)
    
    embed.set_footer(text="🎉 Поздравляем с покупкой!")

    view = AllItemsView(sorted_items)
    await interaction.response.edit_message(content=None, embed=embed, view=view)

class AllItemsView(discord.ui.View):
    def __init__(self, items):
        super().__init__(timeout=60)
        self.items = items
    
    @discord.ui.button(label="📋 Все предметы", style=discord.ButtonStyle.secondary, emoji="📜")
    async def show_all(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="📦 **ВСЕ ПРЕДМЕТЫ ИЗ КЕЙСА**",
            color=discord.Color.blue()
        )
            #Казик еба топовый @Alex_Macregar
        items_text = ""
        total = 0
        for i, item in enumerate(self.items, 1):
            items_text += f"{i}. {item['emoji']} {item['name']} — **{item['value']}💰** *({item['rarity']})*\n"
            total += item['value']
        
        embed.description = items_text
        embed.add_field(name="💰 Общая стоимость", value=f"**{total:,}💰**".replace(",", " "))
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="инвентарь", description="Посмотреть свои предметы")
async def инвентарь(interaction: discord.Interaction):
    user_id = interaction.user.id
    c.execute('SELECT item_name, item_value, item_rarity FROM inventory WHERE user_id = ? ORDER BY item_value DESC LIMIT 20', (user_id,))
    items = c.fetchall()
    
    if not items:
        await interaction.response.send_message("📭 Инвентарь пуст! Купи кейс через /кейсы")
        return
    
    embed = discord.Embed(
        title=f"📦 **ИНВЕНТАРЬ** {interaction.user.name}",
        color=discord.Color.blue()
    )
    
    total_value = 0
    items_text = ""
    for i, (name, value, rarity) in enumerate(items, 1):
        items_text += f"{i}. {name} — **{value}💰** *({rarity})*\n"
        total_value += value
    
    embed.description = items_text
    embed.add_field(name="💰 Общая стоимость", value=f"**{total_value:,}💰**".replace(",", " "))
    embed.add_field(name="📊 Всего предметов", value=f"**{len(items)}**", inline=True)

    c.execute('SELECT COUNT(*) FROM inventory WHERE user_id = ?', (user_id,))
    total_items = c.fetchone()[0]
    
    if total_items > 20:
        embed.set_footer(text=f"Показано 20 из {total_items} предметов")
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="кейсы_доступные", description="Показывает сколько кейсов осталось")
async def кейсы_доступные(interaction: discord.Interaction):
    update_cases()
    
    cheap_available = 10 - len(purchased_cases["дешевый"])
    medium_available = 10 - len(purchased_cases["средний"])
    expensive_available = 10 - len(purchased_cases["дорогой"])
    
    embed = discord.Embed(
        title="📊 **ДОСТУПНЫЕ КЕЙСЫ**",
        color=discord.Color.blue()
    )
    
    embed.add_field(name="🥉 Дешевые", value=f"```{cheap_available}/10 доступно```", inline=True)
    embed.add_field(name="🥈 Средние", value=f"```{medium_available}/10 доступно```", inline=True)
    embed.add_field(name="🥇 Дорогие", value=f"```{expensive_available}/10 доступно```", inline=True)
    
    if cheap_available == 0 and medium_available == 0 and expensive_available == 0:
        embed.add_field(name="⚠️ ВСЕ РАСКУПИЛИ!", value=f"Следующее обновление через {get_time_to_update()}", inline=False)
    #Казик еба топовый @Alex_Macregar
    embed.set_footer(text=f"Обновление через {get_time_to_update()}")
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="кейсы_таймер", description="Показывает время до обновления кейсов")
async def кейсы_таймер(interaction: discord.Interaction):
    now = datetime.datetime.now()
    time_diff = now - last_case_update
    seconds_passed = time_diff.total_seconds()
    
    if seconds_passed >= 1800:
        await interaction.response.send_message("🔄 **Кейсы доступны для обновления!** Используй `/кейсы`")
    else:
        minutes_left = int((1800 - seconds_passed) / 60)
        seconds_left = int((1800 - seconds_passed) % 60)
        
        embed = discord.Embed(
            title="⏳ **ТАЙМЕР ОБНОВЛЕНИЯ**",
            description=f"До обновления кейсов осталось:\n**{minutes_left} минут {seconds_left} секунд**",
            color=discord.Color.blue()
        )
        embed.set_footer(text="Каждые 30 минут появляются новые кейсы!")
        await interaction.response.send_message(embed=embed)

@bot.tree.command(name="дуэль", description="Сразись с другим игроком")
@app_commands.describe(противник="Противник", ставка="Сумма ставки")
async def дуэль(interaction: discord.Interaction, противник: discord.Member, ставка: int):
    if противник.id == interaction.user.id:
        await interaction.response.send_message("❌ Нельзя дуэлировать с самим собой!", ephemeral=True)
        return
    
    if ставка <= 0:
        await interaction.response.send_message("❌ Ставка должна быть положительной!", ephemeral=True)
        return
    
    user1_id = interaction.user.id
    user2_id = противник.id
    
    balance1 = get_balance(user1_id)
    balance2 = get_balance(user2_id)
    
    if balance1 < ставка:
        await interaction.response.send_message(f"❌ У тебя недостаточно средств! Баланс: {balance1}", ephemeral=True)
        return
    
    if balance2 < ставка:
        await interaction.response.send_message(f"❌ У {противник.mention} недостаточно средств!", ephemeral=True)
        return
    
    view = DuelView(противник.id, ставка)
    
    embed = discord.Embed(title="⚔️ Вызов на дуэль!", color=discord.Color.orange())
    embed.add_field(name="Вызвал", value=interaction.user.mention, inline=True)
    embed.add_field(name="Противник", value=противник.mention, inline=True)
    embed.add_field(name="Ставка", value=f"{ставка} кредитов", inline=True)
    embed.set_footer(text="У противника есть 60 секунд, чтобы принять")
    
    await interaction.response.send_message(embed=embed, view=view)

class DuelView(discord.ui.View):
    def __init__(self, opponent_id, bet):
        super().__init__(timeout=60)
        self.opponent_id = opponent_id
        self.bet = bet
    
    @discord.ui.button(label="✅ Принять дуэль", style=discord.ButtonStyle.green)
    async def accept_duel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.opponent_id:
            await interaction.response.send_message("❌ Это не твой вызов!", ephemeral=True)
            return
        
        if get_balance(self.opponent_id) < self.bet:
            await interaction.response.send_message("❌ У тебя недостаточно средств для дуэли!", ephemeral=True)
            return
        
        await interaction.response.defer()
        
        update_balance(interaction.user.id, -self.bet)
        challenger_id = interaction.message.mentions[0].id
        update_balance(challenger_id, -self.bet)
        
        roll1 = random.randint(1, 6) + random.randint(1, 6)  # 2 кубика
        roll2 = random.randint(1, 6) + random.randint(1, 6)
            #Казик еба топовый @Alex_Macregar
        if roll1 > roll2:
            winner = interaction.message.mentions[0]
            prize = self.bet * 2
            update_balance(winner.id, prize)
            result = f"🎉 Победил {winner.mention} со счетом {roll1}:{roll2}!"
        elif roll2 > roll1:
            winner = interaction.user
            prize = self.bet * 2
            update_balance(winner.id, prize)
            result = f"🎉 Победил {winner.mention} со счетом {roll2}:{roll1}!"
        else:
            update_balance(interaction.user.id, self.bet)
            update_balance(challenger_id, self.bet)
            result = f"🤝 Ничья! Оба выбросили {roll1}. Ставки возвращены."
        
        embed = discord.Embed(title="⚔️ Дуэль завершена!", color=discord.Color.gold())
        embed.add_field(name="Участники", value=f"{interaction.message.mentions[0].mention} vs {interaction.user.mention}", inline=False)
        embed.add_field(name="Результат", value=result, inline=False)
        
        await interaction.followup.send(embed=embed)
        self.stop()
    
    @discord.ui.button(label="❌ Отказаться", style=discord.ButtonStyle.red)
    async def reject_duel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.opponent_id and interaction.user.id != interaction.message.mentions[0].id:
            await interaction.response.send_message("❌ Ты не участник этой дуэли!", ephemeral=True)
            return
        
        await interaction.response.send_message("❌ Дуэль отклонена!")
        self.stop()

@bot.tree.command(name="краш", description="Запусти ракету и забери деньги до взрыва")
@app_commands.describe(ставка="Сколько ставишь")
async def краш(interaction: discord.Interaction, ставка: int):
    user_id = interaction.user.id
    balance = get_balance(user_id)
    
    if ставка <= 0 or ставка > balance:
        await interaction.response.send_message("❌ Недостаточно средств или неверная ставка!", ephemeral=True)
        return
    
    await interaction.response.defer()
    
    update_balance(user_id, -ставка)
    
    message = await interaction.followup.send("🚀 Запуск ракеты...")
    await asyncio.sleep(1)
    
    current_mult = 1.0
    exploded = False
    final_mult = 0
    
    view = CrashView(ставка, user_id, message)
    
    for step in range(1, 21):  
        crash_chance = 0.05 + (step * 0.02)
        
        if random.random() < crash_chance:
            exploded = True
            await message.edit(content=f"💥 **ВЗРЫВ!** Ракета взорвалась на x{current_mult:.2f}!", view=None)
            break
        
        current_mult = 1.0 + (step * 0.45) 
        await message.edit(content=f"🚀 Ракета летит... **x{current_mult:.2f}**", view=view)
        await asyncio.sleep(1.2)
    
    if not exploded:
        final_mult = 10.0
        prize = int(ставка * final_mult)
        update_balance(user_id, prize)
        await message.edit(content=f"🏁 **МАКСИМУМ!** Ракета долетела до x10! +{prize}", view=None)
        
        update_stats(user_id, True, ставка, prize)
        #Казик еба топовый @Alex_Macregar
    if exploded:
        update_stats(user_id, False, ставка, 0)

class CrashView(discord.ui.View):
    def __init__(self, bet, user_id, message):
        super().__init__(timeout=30)
        self.bet = bet
        self.user_id = user_id
        self.message = message
        self.clicked = False
    
    @discord.ui.button(label="💰 ЗАБРАТЬ", style=discord.ButtonStyle.green, emoji="💎")
    async def take_money(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Это не твоя игра!", ephemeral=True)
            return
        
        if self.clicked:
            return
        
        self.clicked = True

        content = self.message.content
        try:
            mult_str = content.split("x")[-1]
            current_mult = float(mult_str)
        except:
            current_mult = 1.0
        
        prize = int(self.bet * current_mult)
        update_balance(self.user_id, prize)
        
        await interaction.response.send_message(f"✅ Ты забрал **{prize}** кредитов (x{current_mult:.2f})!")
        await self.message.edit(content=f"✅ ЗАБРАЛ! x{current_mult:.2f} → +{prize}", view=None)

        update_stats(self.user_id, True, self.bet, prize)
        self.stop()

@bot.tree.command(name="кости", description="Брось кости и угадай сумму")
@app_commands.describe(ставка="Сколько ставишь", количество="Количество костей (1-5)", число="Какое число должно выпасть (от 1 до количество*6)")
async def кости(interaction: discord.Interaction, ставка: int, количество: int, число: int):
    user_id = interaction.user.id
    balance = get_balance(user_id)
    
    if ставка <= 0 or ставка > balance:
        await interaction.response.send_message("❌ Недостаточно средств или неверная ставка!", ephemeral=True)
        return
    
    if количество < 1 or количество > 5:
        await interaction.response.send_message("❌ Количество костей должно быть от 1 до 5!", ephemeral=True)
        return
    
    max_sum = количество * 6
    if число < количество or число > max_sum:
        await interaction.response.send_message(f"❌ Число должно быть от {количество} до {max_sum}!", ephemeral=True)
        return
    
    rolls = [random.randint(1, 6) for _ in range(количество)]
    total = sum(rolls)
    
    chance_range = (30, 35)
    base_chance = random.randint(*chance_range)
    
    if total == число:
        prize = int(ставка * 3)  # x3
        update_balance(user_id, prize)
        result = f"🎉 **УГАДАЛ!** +{prize}"
        color = discord.Color.green()
        update_stats(user_id, True, ставка, prize)
    else:
        update_balance(user_id, -ставка)
        result = f"💔 **НЕ УГАДАЛ** -{ставка}"
        color = discord.Color.red()
        update_stats(user_id, False, ставка, 0)
    
    embed = discord.Embed(title="🎲 Кости", color=color)
    embed.add_field(name="Кости", value=' + '.join(map(str, rolls)) + f" = **{total}**", inline=False)
    embed.add_field(name="Твой выбор", value=число, inline=True)
    embed.add_field(name="Результат", value=result, inline=True)
    embed.add_field(name="Новый баланс", value=f"**{get_balance(user_id)}**", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="цвета", description="Ставь на цвет")
@app_commands.describe(ставка="Сколько ставишь", цвет="Выбери цвет")
@app_commands.choices(цвет=[
    app_commands.Choice(name="🔴 Красный (x2)", value="red"),
    app_commands.Choice(name="⚫ Черный (x2)", value="black"),
    app_commands.Choice(name="🟢 Зеленый (x10)", value="green")
])
async def цвета(interaction: discord.Interaction, ставка: int, цвет: str):
    user_id = interaction.user.id
    balance = get_balance(user_id)
    
    if ставка <= 0 or ставка > balance:
        await interaction.response.send_message("❌ Недостаточно средств или неверная ставка!", ephemeral=True)
        return
    
    colors = ["red", "black", "green"]
    weights = [20, 20, 5]  
    
    result_color = random.choices(colors, weights=weights)[0]
    
    color_names = {
        "red": "🔴 Красный",
        "black": "⚫ Черный",
        "green": "🟢 Зеленый"
    }
    
    if цвет == result_color:
        if цвет == "green":
            multiplier = 10
        else:
            multiplier = 2
        
        prize = ставка * multiplier
        update_balance(user_id, prize)
        result_text = f"🎉 **ВЫИГРАЛ!** +{prize}"
        color = discord.Color.green()
        update_stats(user_id, True, ставка, prize)
    else:
        update_balance(user_id, -ставка)
        result_text = f"💔 **ПРОИГРАЛ** -{ставка}"
        color = discord.Color.red()
        update_stats(user_id, False, ставка, 0)
    
    embed = discord.Embed(title="🎨 Цвета", color=color)
    embed.add_field(name="Твой цвет", value=color_names[цвет], inline=True)
    embed.add_field(name="Выпал цвет", value=color_names[result_color], inline=True)
    embed.add_field(name="Результат", value=result_text, inline=False)
    embed.add_field(name="Новый баланс", value=f"**{get_balance(user_id)}**", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="задания", description="Ежедневные задания")
async def задания(interaction: discord.Interaction):
    user_id = interaction.user.id
    today = datetime.date.today().isoformat()
    
    # Получаем статистику игрока
    c.execute('SELECT * FROM stats WHERE user_id = ?', (user_id,))
    stats = c.fetchone()
    
    if not stats:
        await interaction.response.send_message("📊 Сыграй хотя бы одну игру, чтобы открыть задания!")
        return
    
    games = stats[1]
    wins = stats[2]
    
    tasks = [
        {"name": "🎲 Новичок", "desc": "Сыграй 5 игр", "progress": min(games, 5), "total": 5, "reward": 100},
        {"name": "🏆 Победитель", "desc": "Выиграй 3 игры", "progress": min(wins, 3), "total": 3, "reward": 150},
        {"name": "💰 Ставки", "desc": "Сделай ставок на 1000", "progress": min(stats[5] // 1000, 1) if stats[5] >= 1000 else 0, "total": 1, "reward": 200}
    ]
    
    embed = discord.Embed(title="📋 Ежедневные задания", color=discord.Color.blue())
    
    completed_all = True
    total_reward = 0
    
    for task in tasks:
        if task["progress"] >= task["total"]:
            status = "✅"
        else:
            status = "⏳"
            completed_all = False
            #Казик еба топовый @Alex_Macregar
        embed.add_field(
            name=f"{status} {task['name']}",
            value=f"{task['desc']}\nПрогресс: {task['progress']}/{task['total']}\nНаграда: {task['reward']}",
            inline=False
        )
        total_reward += task["reward"] if task["progress"] >= task["total"] else 0
    
    if completed_all:
        embed.add_field(name="🎉 Все задания выполнены!", value=f"Награда: +{total_reward}", inline=False)
        update_balance(user_id, total_reward)
    
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="банк", description="Положи деньги под проценты")
async def банк(interaction: discord.Interaction):
    embed = discord.Embed(title="🏦 Банк", color=discord.Color.gold())
    embed.add_field(name="Депозит", value="Проценты: 1.1% - 2% в день\nРиска нет, деньги в безопасности", inline=False)
    embed.add_field(name="Команды", value="/положить [сумма] - положить деньги\n/снять - снять деньги с процентами", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="положить", description="Положить деньги в банк")
@app_commands.describe(сумма="Сколько положить")
async def положить(interaction: discord.Interaction, сумма: int):
    user_id = interaction.user.id
    balance = get_balance(user_id)
    
    if сумма <= 0 or сумма > balance:
        await interaction.response.send_message("❌ Недостаточно средств или неверная сумма!", ephemeral=True)
        return

    c.execute('SELECT * FROM bank WHERE user_id = ?', (user_id,))
    deposit = c.fetchone()
    
    if deposit:
        await interaction.response.send_message("❌ У тебя уже есть активный депозит! Сначала сними его.", ephemeral=True)
        return
    
    interest = round(random.uniform(1.1, 2.0), 1)
    now = datetime.datetime.now().isoformat()
    
    update_balance(user_id, -сумма)
    c.execute('INSERT INTO bank (user_id, deposit, deposit_time, interest_rate) VALUES (?, ?, ?, ?)',
              (user_id, сумма, now, interest))
    conn.commit()
    
    embed = discord.Embed(title="🏦 Депозит открыт", color=discord.Color.green())
    embed.add_field(name="Сумма", value=f"{сумма} кредитов", inline=True)
    embed.add_field(name="Процент", value=f"{interest}% в день", inline=True)
    embed.add_field(name="Новый баланс", value=f"**{get_balance(user_id)}**", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="снять", description="Снять деньги из банка с процентами")
async def снять(interaction: discord.Interaction):
    user_id = interaction.user.id
    
    c.execute('SELECT deposit, deposit_time, interest_rate FROM bank WHERE user_id = ?', (user_id,))
    deposit = c.fetchone()
    
    if not deposit:
        await interaction.response.send_message("❌ У тебя нет активного депозита!", ephemeral=True)
        return
    
    deposit_amount, deposit_time_str, interest_rate = deposit
    deposit_time = datetime.datetime.fromisoformat(deposit_time_str)
    now = datetime.datetime.now()
    
    days_passed = (now - deposit_time).days
    if days_passed < 1:
        days_passed = 1 
    
    interest_multiplier = 1 + (interest_rate / 100 * days_passed)
    total = int(deposit_amount * interest_multiplier)
    
    c.execute('DELETE FROM bank WHERE user_id = ?', (user_id,))
    update_balance(user_id, total)
    
    profit = total - deposit_amount
    
    embed = discord.Embed(title="🏦 Депозит закрыт", color=discord.Color.green())
    embed.add_field(name="Было положено", value=f"{deposit_amount}", inline=True)
    embed.add_field(name="Процент", value=f"{interest_rate}%", inline=True)
    embed.add_field(name="Дней прошло", value=days_passed, inline=True)
    embed.add_field(name="Получено", value=f"**{total}** (+{profit})", inline=True)
    embed.add_field(name="Новый баланс", value=f"**{get_balance(user_id)}**", inline=False)
    
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="статистика", description="Показать твою игровую статистику")
async def статистика(interaction: discord.Interaction):
    user_id = interaction.user.id
    
    c.execute('SELECT * FROM stats WHERE user_id = ?', (user_id,))
    stats = c.fetchone()
    
    if not stats:
        await interaction.response.send_message("📊 Ты еще не играл!")
        return
    
    embed = discord.Embed(title=f"📊 Статистика {interaction.user.name}", color=discord.Color.blue())
    embed.add_field(name="💰 Баланс", value=get_balance(user_id), inline=True)
    embed.add_field(name="🎮 Игр сыграно", value=stats[1], inline=True)
    embed.add_field(name="✅ Побед", value=stats[2], inline=True)
    embed.add_field(name="❌ Поражений", value=stats[3], inline=True)
    embed.add_field(name="🏆 Макс. выигрыш", value=stats[4], inline=True)
    embed.add_field(name="💎 Всего ставок", value=stats[5], inline=True)
    
    if stats[1] > 0:
        win_rate = (stats[2] / stats[1]) * 100
        embed.add_field(name="📈 Винрейт", value=f"{win_rate:.1f}%", inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="топ", description="Топ 10 богачей сервера")
async def топ(interaction: discord.Interaction):
    c.execute('SELECT user_id, balance FROM users ORDER BY balance DESC LIMIT 10')
    top_users = c.fetchall()
    
    embed = discord.Embed(title="🏆 Топ богачей", color=discord.Color.gold())
    
    description = ""
    for i, (user_id, balance) in enumerate(top_users, 1):
        user = bot.get_user(user_id)
        if user:
            name = user.name
        else:
            name = f"ID: {user_id}"
        
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "📌"
        description += f"{medal} **{i}.** {name} — **{balance}** кредитов\n"
    
    embed.description = description
    await interaction.response.send_message(embed=embed)
    #Казик еба топовый @Alex_Macregar
if __name__ == "__main__":
    bot.run(TOKEN)