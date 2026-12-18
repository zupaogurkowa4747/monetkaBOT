import aiosqlite
import time
import math
async def table_users(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        balance INTEGER DEFAULT 0,
                        job_id TEXT DEFAULT 'bezrobotny',
                        job_level INTEGER DEFAULT 1,
                        job_exp INTEGER DEFAULT 0,
                        last_time_worked REAL DEFAULT 0,
                        last_time_job_changed REAL DEFAULT 0,
                        dev_points INTEGER DEFAULT 0)''')
    try:
        await db.execute("ALTER TABLE users ADD COLUMN dev_points INTEGER DEFAULT 0")
    except Exception:
        pass

    try:
        await db.execute("ALTER TABLE minigames_count ADD COLUMN dev_points INTEGER DEFAULT 0")
    except Exception:
        pass

    await db.commit()

async def get_dev_points(db, user_id):
    async with db.execute("SELECT dev_points FROM users WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row and row[0] is not None else 0

async def add_dev_points(db, user_id, amount):
    await db.execute("""INSERT INTO users (user_id, dev_points) VALUES (?, ?)ON CONFLICT(user_id) DO UPDATE SET dev_points = dev_points + ?""", (user_id, amount, amount))
    await db.commit()

async def development_tree_table(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS development_tree (
                        user_id INTEGER PRIMARY KEY,
                        cd_level INTEGER,
                        exp_level INTEGER,
                        money_level INTEGER,
                        getting_points_level INTEGER,
                        last_dp_claim REAL DEFAULT 0.0
                        )''')
    try:
        await db.execute("ALTER TABLE development_tree ADD COLUMN last_dp_claim REAL DEFAULT 0.0")
    except Exception:
        pass
    await db.commit()

async def get_dp_claim_info(db, user_id: int):
    async with db.execute("SELECT getting_points_level, last_dp_claim FROM development_tree WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        if row:
            return row[0] or 0, row[1] or 0.0
        return 0, 0.0

async def update_dp_claim_time(db, user_id: int, current_time: float):
    await db.execute("UPDATE development_tree SET last_dp_claim = ? WHERE user_id = ?", (current_time, user_id))
    await db.commit()

async def add_tree_level(db, user_id: int, column_name: str, amount: int = 1):
    await db.execute('''INSERT INTO development_tree (user_id, cd_level, exp_level, money_level, getting_points_level)
                        VALUES (?, 0, 0, 0, 0, 0)
                        ON CONFLICT (user_id) DO NOTHING''',(user_id,))

    query = f"""
            UPDATE development_tree
            SET {column_name} = {column_name} + ?
            WHERE user_id = ?"""
    await db.execute(query, (amount, user_id))
    await db.commit()

async def get_development_tree(db, user_id: int):
    async with db.execute("SELECT cd_level, exp_level, money_level, getting_points_level FROM development_tree WHERE user_id = ?",(user_id,)) as cursor:
        row = await cursor.fetchone()
        if not row:
            return {"cd_level": 0, "exp_level": 0, "money_level": 0, "getting_points_level": 0}
        return {
            "cd_level": row[0] or 0,
            "exp_level": row[1] or 0,
            "money_level": row[2] or 0,
            "getting_points_level": row[3] or 0,
        }
async def table_items(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        item_id TEXT,
                        FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE)''')
    await db.commit()

async def shop_items(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS shop_inventory (
                        item_id TEXT PRIMARY KEY,
                        price INTEGER,
                        description TEXT,
                        bonus_multiplier REAL)''')
    await db.commit()

async def table_virtual_weather(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS virtual_weather (
                        id INTEGER PRIMARY KEY,
                        weather_type TEXT,
                        last_updated REAL)''')
    await db.execute('''INSERT OR IGNORE INTO virtual_weather (id, weather_type, last_updated)
                        VALUES(1, 'Słonecznie', 0)''')
    await db.commit()

async def last_time_weather_updated(db):
    async with db.execute("SELECT last_updated FROM virtual_weather WHERE ID = 1", ()) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else 0.0

async def get_balance(db, user_id):
    async with db.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else 0

async def get_user_job(db, user_id):
    async with db.execute("SELECT job_id FROM users WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else None

async def has_item(db, user_id, item):
    async with db.execute("SELECT 1 FROM items WHERE user_id = ? AND item_id = ?", (user_id, item)) as cursor:
        row = await cursor.fetchone()
        return row is not None

async def add_money(db, user_id, amount):
    await db.execute("INSERT INTO users (user_id, balance) VALUES (?, ?) ON CONFLICT (user_id) DO UPDATE SET balance = balance + excluded.balance", (user_id, amount))
    await db.commit()
    async with db.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        return row[0]

import time

async def set_job(db, user_id, job):
    current_time = time.time()
    await db.execute("""
        INSERT INTO users (user_id, job_id, last_time_job_changed) 
        VALUES (?, ?, ?) 
        ON CONFLICT(user_id) DO UPDATE SET 
            job_id = excluded.job_id,
            last_time_job_changed = excluded.last_time_job_changed
    """, (user_id, job, current_time))
    await db.commit()

async def get_last_job_change(db, user_id):
    async with db.execute("SELECT last_time_job_changed FROM users WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else 0.0

async def players_inventory(db, user_id):
    async with db.execute("SELECT item_id FROM items WHERE user_id = ?", (user_id,)) as cursor:
        rows = await cursor.fetchall()
        return [row[0] for row in rows]

async def jobs_level_table(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS jobs_level (
                        user_id INTEGER,
                        job_id TEXT DEFAULT 'bezrobotny',
                        job_level INTEGER DEFAULT 1,
                        exp INTEGER DEFAULT 0,
                        PRIMARY KEY(user_id, job_id))''')
    await db.commit()

async def get_job_level(db, user_id, job_id):
    async with db.execute("SELECT job_level, exp FROM jobs_level WHERE user_id = ? AND job_id = ?", (user_id, job_id)) as cursor:
        row = await cursor.fetchone()
        return row if row else (1, 0)

async def add_job_level(db, user_id, job_id, exp):
    await db.execute("INSERT INTO jobs_level (user_id, job_id, job_level, exp) VALUES (?, ?, 1, ?) ON CONFLICT (user_id, job_id) DO UPDATE SET exp = jobs_level.exp + excluded.exp", (user_id, job_id, exp))
    await db.commit()

def get_required_exp(level: int) -> int:
    return int(70 * (level ** 1.4))

async def check_level_up(db, user_id, job_id):
    job_level, exp = await get_job_level(db, user_id, job_id)
    leveled_up = False
    while True:
        required_exp = get_required_exp(job_level)
        if exp >= required_exp:
            exp -= required_exp
            job_level += 1
            leveled_up = True
        else:
            break
    if leveled_up:
        await db.execute("UPDATE jobs_level SET job_level = ?, exp = ? WHERE user_id = ? AND job_id = ?",
                         (job_level, exp, user_id, job_id))
        await db.commit()
        return True
    return False

async def get_current_weather(db):
    async with db.execute("SELECT weather_type FROM virtual_weather WHERE ID = 1") as cursor:
        row = await cursor.fetchone()
        return row[0] if row else "Słonecznie"

async def set_current_weather(db, new_weather):
    now = time.time()
    await db.execute("UPDATE virtual_weather SET weather_type = ?, last_updated = ? WHERE ID = 1", (new_weather, now))
    await db.commit()

async def table_server_config(db):
    await db.execute("""CREATE TABLE IF NOT EXISTS server_config (
                        guild_id INTEGER PRIMARY KEY,
                        weather_channel_id INTEGER)""")
    await db.commit()

async def set_raports_channel(db, guild_id, channel_id):
    await db.execute("INSERT INTO server_config (guild_id, weather_channel_id) VALUES (?, ?) ON CONFLICT (guild_id) DO UPDATE SET weather_channel_id = excluded.weather_channel_id", (guild_id, channel_id))
    await db.commit()

async def get_all_weather_channels(db):
    async with db.execute("SELECT weather_channel_id FROM server_config") as cursor:
        rows = await cursor.fetchall()
        return [row[0] for row in rows]

async def table_ai_responses(db):
    await db.execute("""CREATE TABLE IF NOT EXISTS ai_responses (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        job_id TEXT,
                        tier TEXT,
                        text TEXT)""")
    await db.commit()


async def save_ai_responses(db, job_id, tier, texts_list):
    for text in texts_list:
        await db.execute("INSERT INTO ai_responses (job_id, tier, text) VALUES (?, ?, ?)", (job_id, tier, text))
    await db.commit()

async def get_random_ai_response(db, job_id, tier):
    async with db.execute("SELECT text FROM ai_responses WHERE job_id = ? AND tier = ? ORDER BY RANDOM() LIMIT 1", (job_id, tier)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else "Pracujesz w milczeniu..."

async def table_economy(db):
    await db.execute("""CREATE TABLE IF NOT EXISTS economy_state (
                        id INTEGER PRIMARY KEY,
                        global_price_multiplier REAL default 1.0,
                        inflation_active INTEGER default 0,
                        last_inflation_rate REAL default 0.0,
                        last_updated REAL default 0.0)""")
    try:
        await db.execute("ALTER TABLE economy_state ADD COLUMN last_updated REAL DEFAULT 0.0")
    except Exception:
        pass
    await db.execute("INSERT OR IGNORE INTO economy_state (id) VALUES (1)")
    await db.commit()

async def get_economy_state(db):
    async with db.execute("SELECT global_price_multiplier, inflation_active, last_inflation_rate FROM economy_state WHERE id = 1") as cursor:
        row = await cursor.fetchone()
        return row if row else (1.0, 0, 0.0)

async def update_economy_state(db, multiplier, active, rate):
    now = time.time()
    await db.execute("UPDATE economy_state SET global_price_multiplier = ?, inflation_active = ?, last_inflation_rate = ?, last_updated = ? WHERE id = 1", (multiplier, active, rate, now))
    await db.commit()

async def get_last_inflation_time(db):
    async with db.execute("SELECT last_updated FROM economy_state WHERE id = 1") as cursor:
        row = await cursor.fetchone()
        return row[0] if row and row[0] is not None else 0.0

async def get_total_wealth(db):
    async with db.execute("SELECT SUM(balance) FROM users") as cursor:
        row = await cursor.fetchone()
        return row[0] if row and row[0] is not None else 0

async def user_qualifications(db):
    await db.execute("""CREATE TABLE IF NOT EXISTS user_qualifications (
                        user_id INTEGER,
                        qualification TEXT,
                        PRIMARY KEY (user_id, qualification))""")
    await db.commit()

async def has_qualification(db, user_id: int, qualification: str) -> bool:
    async with db.execute("SELECT 1 FROM user_qualifications WHERE user_id = ? AND qualification = ?", (user_id, qualification)) as cursor:
        return await cursor.fetchone() is not None

async def add_qualification(db, user_id: int, qualification: str):
    await db.execute("INSERT OR IGNORE INTO user_qualifications (user_id, qualification) VALUES (?, ?)", (user_id, qualification))
    await db.commit()

async def table_bot_state(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS bot_state (
                        key TEXT PRIMARY KEY,
                        val REAL)''')
    await db.commit()

async def get_state_timestamp(db, key: str) -> float:
    async with db.execute("SELECT val FROM bot_state WHERE key = ?", (key,)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else 0.0

async def set_state_timestamp(db, key: str, timestamp: float):
    await db.execute("INSERT OR REPLACE INTO bot_state (key, val) VALUES (?, ?)", (key, timestamp))
    await db.commit()

async def table_user_stocks(db):
    await db.execute("""CREATE TABLE IF NOT EXISTS user_stocks (
                        user_id INTEGER,
                        stock_id TEXT,
                        amount INTEGER DEFAULT 0,
                        avg_buy_price REAL DEFAULT 0.0,
                        PRIMARY KEY (user_id, stock_id))""")
    try:
        await db.execute("ALTER TABLE user_stocks ADD COLUMN avg_buy_price REAL DEFAULT 0.0")
    except Exception:
        pass
    await db.commit()


async def add_user_stock(db, user_id, stock_id, amount, current_unit_price=0):
    async with db.execute("SELECT amount, avg_buy_price FROM user_stocks WHERE user_id = ? AND stock_id = ?",
                          (user_id, stock_id)) as cursor:
        row = await cursor.fetchone()

    old_amount = row[0] if row else 0
    old_avg = row[1] if row else 0.0

    if amount > 0:
        new_amount = old_amount + amount
        new_avg = ((old_amount * old_avg) + (amount * current_unit_price)) / new_amount
        await db.execute("""
            INSERT INTO user_stocks (user_id, stock_id, amount, avg_buy_price) 
            VALUES (?, ?, ?, ?) 
            ON CONFLICT(user_id, stock_id) DO UPDATE SET 
                amount = excluded.amount,
                avg_buy_price = excluded.avg_buy_price
        """, (user_id, stock_id, new_amount, new_avg))
    else:
        new_amount = old_amount + amount
        if new_amount <= 0:
            await db.execute("DELETE FROM user_stocks WHERE user_id = ? AND stock_id = ?", (user_id, stock_id))
        else:
            await db.execute("UPDATE user_stocks SET amount = ? WHERE user_id = ? AND stock_id = ?",
                             (new_amount, user_id, stock_id))

    await db.commit()


async def get_user_stocks(db, user_id):
    async with db.execute("SELECT stock_id, amount, avg_buy_price FROM user_stocks WHERE user_id = ? AND amount > 0",
                          (user_id,)) as cursor:
        return await cursor.fetchall()

async def get_stock_amount(db, user_id: int, stock_id: str) -> int:
    async with db.execute("SELECT amount FROM user_stocks WHERE user_id = ? AND stock_id = ?", (user_id, stock_id)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row else 0

async def init_stocks_table(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS stock_prices (
            ticker TEXT PRIMARY KEY,
            price INTEGER)''')
    await db.commit()


async def load_and_sync_stocks(db, stocks_dict):
    await init_stocks_table(db)

    async with db.execute("SELECT ticker, price FROM stock_prices") as cursor:
        rows = await cursor.fetchall()

    db_prices = {row[0]: row[1] for row in rows}

    for ticker, data in stocks_dict.items():
        if ticker in db_prices:
            data["price"] = db_prices[ticker]
        else:
            await db.execute("INSERT INTO stock_prices (ticker, price) VALUES (?, ?)",(ticker, data["price"]))
    await db.commit()


async def save_stock_prices(db, stocks_dict):
    records = [(ticker, data["price"]) for ticker, data in stocks_dict.items()]

    await db.executemany("INSERT OR REPLACE INTO stock_prices (ticker, price) VALUES (?, ?)",records)
    await db.commit()

async def get_all_stock_prices(db):
    async with db.execute("SELECT ticker, price FROM stock_prices") as cursor:
        rows = await cursor.fetchall()
        return {row[0]: row[1] for row in rows}

async def user_courses_table(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS user_courses_active (
                        user_id INTEGER PRIMARY KEY,
                        course_id TEXT,
                        finish_timestamp REAL)''')
    await db.commit()

async def get_active_course(db, user_id: int):
    async with db.execute("SELECT course_id, finish_timestamp FROM user_courses_active WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        if row:
            return (row[0], row[1])
    return None


async def start_course(db, user_id: int, course_id: str, finish_timestamp: float):
    await db.execute("INSERT OR REPLACE INTO user_courses_active (user_id, course_id, finish_timestamp) VALUES (?, ?, ?)",(user_id, course_id, finish_timestamp))
    await db.commit()

async def get_total_sum_job_levels(db, user_id: int) -> int:
    async with db.execute("SELECT SUM(job_level) FROM jobs_level WHERE user_id = ?", (user_id,)) as cursor:
        row = await cursor.fetchone()
        return row[0] if row and row[0] is not None else 1


async def minigames_count_table(db):
    await db.execute('''CREATE TABLE IF NOT EXISTS minigames_count (
                        user_id INTEGER PRIMARY KEY,
                        work_count INTEGER DEFAULT 0,
                        slots_count INTEGER DEFAULT 0,
                        bj_win_count INTEGER DEFAULT 0,
                        bj_lose_count INTEGER DEFAULT 0,
                        bj_draw_count INTEGER DEFAULT 0,
                        bj_profit INTEGER DEFAULT 0,
                        slots_profit INTEGER DEFAULT 0,
                        slots_max_win INTEGER DEFAULT 0,
                        bj_max_win INTEGER DEFAULT 0,
                        daily_streak INTEGER DEFAULT 0,
                        last_daily TEXT DEFAULT '0')''')

    for column_def in [
        "bj_draw_count INTEGER DEFAULT 0",
        "bj_profit INTEGER DEFAULT 0",
        "slots_profit INTEGER DEFAULT 0",
        "slots_max_win INTEGER DEFAULT 0",
        "bj_max_win INTEGER DEFAULT 0",
        "daily_streak INTEGER DEFAULT 0",
        "last_daily TEXT DEFAULT '0'",
    ]:
        try:
            await db.execute(f"ALTER TABLE minigames_count ADD COLUMN {column_def}")
        except Exception:
            pass

    await db.commit()

async def add_user_stat(db, user_id: int, column_name: str, amount: int = 1):
    await db.execute("""
        INSERT INTO minigames_count (user_id, work_count, slots_count, bj_win_count, bj_lose_count, bj_draw_count)
        VALUES (?, 0, 0, 0, 0, 0)
        ON CONFLICT(user_id) DO NOTHING
    """, (user_id,))


    query = f"""
        UPDATE minigames_count 
        SET {column_name} = {column_name} + ? 
        WHERE user_id = ?
    """
    await db.execute(query, (amount, user_id))
    await db.commit()


async def get_user_daily_data(db, user_id):
    async with db.execute("SELECT last_daily, daily_streak FROM minigames_count WHERE user_id = ?", (user_id,)) as cursor:
        return await cursor.fetchone()

async def update_user_daily(db, user_id, streak, last_daily_str):
    await db.execute("""
        INSERT INTO minigames_count (user_id, daily_streak, last_daily) VALUES (?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET daily_streak = ?, last_daily = ?""",
        (user_id, streak, last_daily_str, streak, last_daily_str))
    await db.commit()

async def turn_on_table(db):
    await table_users(db)
    await table_virtual_weather(db)
    await table_items(db)
    await shop_items(db)
    await jobs_level_table(db)
    await table_server_config(db)
    await table_ai_responses(db)
    await table_economy(db)
    await user_qualifications(db)
    await table_bot_state(db)
    await table_user_stocks(db)
    await init_stocks_table(db)
    await user_courses_table(db)
    await minigames_count_table(db)
    await development_tree_table(db)