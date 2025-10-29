import logging
from datetime import datetime, date, time, timedelta
import requests
import pytz
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler,
    MessageHandler, filters, CallbackQueryHandler
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# --- CONFIG ---
# Agar lokal test qilayotgan bo'lsangiz, BOT_TOKEN ni shu yerga yozishingiz mumkin
BOT_TOKEN = os.environ.get("BOT_TOKEN") or "8383292049:AAGdfPEQkS2aDlhccAihAyP9RT1C-mtKDYI"

BOT_USERNAME = "namozvaqtlari_eslatmabot"
LAT = 41.2995
LON = 69.2401
TIMEZONE = "Asia/Tashkent"
# ---------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
TZ = pytz.timezone(TIMEZONE)
scheduler = AsyncIOScheduler(timezone=TZ)


# --- Namoz vaqtlarini olish ---
def get_prayer_times():
    today = date.today().strftime("%Y-%m-%d")
    url = f"http://api.aladhan.com/v1/timings/{today}?latitude={LAT}&longitude={LON}&method=2"
    r = requests.get(url)
    data = r.json()
    return data["data"]["timings"]


# --- Eslatma yuborish ---
async def send_prayer_reminder(bot, chat_id, text):
    await bot.send_message(chat_id, text)


def schedule_prayers(chat_id, app):
    timings = get_prayer_times()
    prayer_order = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    for p in prayer_order:
        pray_time_str = timings[p]
        pray_hour, pray_minute = map(int, pray_time_str.split(":"))
        remind_time = TZ.localize(datetime.combine(date.today(), time(pray_hour, pray_minute))) - timedelta(minutes=5)

        scheduler.add_job(
            send_prayer_reminder,
            trigger='date',
            run_date=remind_time,
            args=[app.bot, chat_id, f"⏰ {p} namozi 5 daqiqa qoldi!\nNamoz vaqti: {pray_time_str}"]
        )

    # Static eslatmalar: ertalab 6:00 va kech 19:30
    morning_time = TZ.localize(datetime.combine(date.today(), time(6, 0)))
    evening_time = TZ.localize(datetime.combine(date.today(), time(19, 30)))

    scheduler.add_job(send_prayer_reminder, 'date', run_date=morning_time,
                      args=[app.bot, chat_id, "🌅 Ertalabki eslatma: Bugungi namoz vaqtlarini tekshiring!"])
    scheduler.add_job(send_prayer_reminder, 'date', run_date=evening_time,
                      args=[app.bot, chat_id, "🌙 Kechki eslatma: Bugungi namoz vaqtlarini tekshiring!"])


# --- Komandalar ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    schedule_prayers(chat_id, context.application)

    keyboard = [[InlineKeyboardButton("Bugungi namoz vaqtlarini ko‘rish", callback_data="today")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    text = (
        f"ASSALOMU ALEYKUM!\n\nMen {BOT_USERNAME} — Namoz vaqtlarini eslatib turadigan botman.\n"
        "Siz men bilan quyidagilarni qilishingiz mumkin:\n"
        "✅ /start - Botni ishga tushirish va eslatmalarni rejalashtirish\n"
        "✅ Inline tugma - Bugungi namoz vaqtlarini ko‘rish\n"
        "Shuningdek, har kuni ertalab 6:00 va kech 19:30 sizga eslatmalar yuboriladi.\n"
        "Har bir namozdan 5 daqiqa oldin ham eslatma keladi."
    )
    await update.message.reply_text(text, reply_markup=reply_markup)


async def today_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    timings = get_prayer_times()
    text = "📅 Bugungi namoz vaqtlar:\n\n"
    for p in ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]:
        text += f"{p}: {timings[p]}\n"
    await query.message.reply_text(text)


async def reply_prayer_times(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    timings = get_prayer_times()
    text = "📅 Bugungi namoz vaqtlar:\n\n"
    for p in ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]:
        text += f"{p}: {timings[p]}\n"
    await context.bot.send_message(chat_id, text)


# --- Main ---
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(today_callback, pattern="today"))
    app.add_handler(MessageHandler(filters.TEXT & filters.Regex(rf"@{BOT_USERNAME}"), reply_prayer_times))

    scheduler.start()  # apscheduler ishga tushadi

    print("✅ Bot ishga tushdi va eslatmalarni kutmoqda...")
    app.run_polling()


if __name__ == "__main__":
    main()
