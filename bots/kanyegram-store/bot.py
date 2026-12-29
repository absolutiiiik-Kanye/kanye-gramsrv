import asyncio
import os
import random
import sqlite3
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_IDS = {int(x.strip()) for x in os.environ["ADMIN_IDS"].split(",") if x.strip()}
DB = Path(os.getenv("DB_PATH", "/data/store.sqlite3"))
dp = Dispatcher()
pending = {}

SHOP = (
    "🛍 Магазин KanyeGram\n\n"
    "• Покупка номера +888 — @stgic\n"
    "• Telegram Stars и метки за Stars — @stgic\n"
    "• Покупка за рубли и Gram — @LaChauviere\n\n"
    "Уточняйте наличие и условия у продавца."
)

def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, username TEXT, name TEXT, label TEXT UNIQUE,
        gram INTEGER NOT NULL DEFAULT 0, stars INTEGER NOT NULL DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS ledger(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, asset TEXT,
        amount INTEGER, admin_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.commit()
    return c

def user(u):
    with db() as c:
        c.execute("INSERT INTO users(id,username,name) VALUES(?,?,?) "
                  "ON CONFLICT(id) DO UPDATE SET username=excluded.username,name=excluded.name",
                  (u.id, u.username or "", u.full_name or ""))

def menu():
    k = InlineKeyboardBuilder()
    k.button(text="📱 Получить номер", callback_data="number")
    k.button(text="🛍 Магазин", callback_data="shop")
    k.button(text="👤 Мой профиль", callback_data="profile")
    k.adjust(1)
    return k.as_markup()

def admin_menu():
    k = InlineKeyboardBuilder()
    k.button(text="📱 Выдать номер", callback_data="a:number")
    k.button(text="💎 Начислить Gram", callback_data="a:gram")
    k.button(text="⭐ Начислить Stars", callback_data="a:stars")
    k.button(text="📊 Статистика", callback_data="a:stats")
    k.adjust(1)
    return k.as_markup()

@dp.message(CommandStart())
async def start(m: Message):
    user(m.from_user)
    await m.answer(
        "Добро пожаловать в KanyeGram!\n"
        "Автоматически выдаваемые номера — демонстрационные обозначения, "
        "они не являются телефонными линиями и не принимают SMS или звонки.",
        reply_markup=menu())

@dp.callback_query(F.data == "number")
async def number(q: CallbackQuery):
    user(q.from_user)
    with db() as c:
        row = c.execute("SELECT label FROM users WHERE id=?", (q.from_user.id,)).fetchone()
        label = row[0] if row and row[0] else None
        if not label:
            for _ in range(100):
                candidate = f"+7 000 {random.randrange(1000):03d}-{random.randrange(100):02d}-{random.randrange(100):02d}"
                try:
                    c.execute("UPDATE users SET label=? WHERE id=?", (candidate, q.from_user.id))
                    c.commit()
                    label = candidate
                    break
                except sqlite3.IntegrityError:
                    continue
    await q.message.answer(f"📱 Ваше демонстрационное обозначение: {label}")
    await q.answer()

@dp.callback_query(F.data == "shop")
async def shop(q: CallbackQuery):
    await q.message.answer(SHOP)
    await q.answer()

@dp.callback_query(F.data == "profile")
async def profile(q: CallbackQuery):
    user(q.from_user)
    with db() as c:
        row = c.execute("SELECT label,gram,stars FROM users WHERE id=?", (q.from_user.id,)).fetchone()
    await q.message.answer(
        f"👤 KanyeGram\nID: {q.from_user.id}\nНомер: {row[0] or 'не выдан'}\n"
        f"Внутренний Gram: {row[1]}\nВнутренние Stars: {row[2]}\n\n"
        "Это тестовый внутренний учёт, не реальные токены или Telegram Stars.")
    await q.answer()

@dp.message(Command("admin"))
async def admin(m: Message):
    if m.from_user.id not in ADMIN_IDS:
        return await m.answer("Нет доступа.")
    await m.answer("⚙️ Админ-панель KanyeGram", reply_markup=admin_menu())

@dp.callback_query(F.data.startswith("a:"))
async def admin_action(q: CallbackQuery):
    if q.from_user.id not in ADMIN_IDS:
        return await q.answer("Нет доступа", show_alert=True)
    action = q.data.split(":", 1)[1]
    if action == "stats":
        with db() as c:
            n = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            labels = c.execute("SELECT COUNT(*) FROM users WHERE label IS NOT NULL").fetchone()[0]
        await q.message.answer(f"Пользователей: {n}\nВыдано обозначений: {labels}")
    else:
        pending[q.from_user.id] = action
        prompts = {
            "number": "Формат: Telegram_ID | номер-обозначение\nПример: 123456789 | +888 123 456",
            "gram": "Формат: Telegram_ID | количество Gram\nПример: 123456789 | 100",
            "stars": "Формат: Telegram_ID | количество Stars\nПример: 123456789 | 50",
        }
        await q.message.answer(prompts[action])
    await q.answer()

@dp.message()
async def admin_input(m: Message):
    if m.from_user.id not in ADMIN_IDS or m.from_user.id not in pending:
        return
    action = pending.pop(m.from_user.id)
    try:
        uid_s, value = [x.strip() for x in (m.text or "").split("|", 1)]
        uid = int(uid_s)
        with db() as c:
            c.execute("INSERT OR IGNORE INTO users(id,username,name) VALUES(?,?,?)",
                      (uid, "", f"User {uid}"))
            if action == "number":
                if not value or len(value) > 40:
                    raise ValueError("Обозначение должно быть от 1 до 40 символов.")
                c.execute("UPDATE users SET label=? WHERE id=?", (value, uid))
                result = f"Обозначение {value} назначено пользователю {uid}."
            else:
                amount = int(value)
                if not 1 <= amount <= 1000000000:
                    raise ValueError("Количество должно быть от 1 до 1 000 000 000.")
                col = "gram" if action == "gram" else "stars"
                asset = "Gram" if action == "gram" else "Stars"
                c.execute(f"UPDATE users SET {col}={col}+? WHERE id=?", (amount, uid))
                c.execute("INSERT INTO ledger(user_id,asset,amount,admin_id) VALUES(?,?,?,?)",
                          (uid, asset, amount, m.from_user.id))
                result = f"Начислено {amount} внутренних {asset} пользователю {uid}."
            c.commit()
        await m.answer("✅ " + result, reply_markup=admin_menu())
        try:
            await m.bot.send_message(uid, "Ваш профиль KanyeGram обновлён. Откройте /start → Мой профиль.")
        except Exception:
            pass
    except Exception as e:
        await m.answer(f"Ошибка: {e}\nОткройте /admin и повторите.")

async def main():
    db().close()
    await dp.start_polling(Bot(TOKEN))

if __name__ == "__main__":
    asyncio.run(main())
