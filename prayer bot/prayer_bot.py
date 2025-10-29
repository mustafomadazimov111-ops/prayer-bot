import logging
from datetime import datetime, date, time, timedelta
import requests
import pytz
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, ContextTypes, CommandHandler,
    MessageHandler, filters, CallbackQueryHandler
)

# --- CONFIG ---
BOT_TOKEN = "8383292049:AAGdfPEQkS2aDlhccAihAyP9RT1C-mtKDYI"
BOT_USERNAME = "namozvaqtlari_eslatmabot"  # @sizning bot username (@ belgisi yo'q)
LAT = 41.2995
LON = 69.2401
TIMEZONE = "Asia/Tashkent"
# ---------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
TZ = pytz.timezone(TIMEZONE)

# --- Namoz vaqtlarini olish ---
def get_prayer_times():
    today = date.today().strftime("%Y-%m-%d")
    url = f"http://api.aladhan.com/v1/timings/{today}?latitude={LAT}&longitude={LON}&method=2"
    r = requests.get(url)
    data = r.json()
    return data["data"]["timings"]

# --- Eslatma yuborish ---
async def send_prayer_reminder(context: ContextTypes.DEFAULT_TYPE):
    job_data = context.job.data
    chat_id = job_data["chat_id"]
    text = job_data["text"]
    await context.bot.send_message(chat_id, text)

def schedule_prayers_for_chat(job_queue, chat_id):
    timings = get_prayer_times()
    prayer_order = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

    # Har bir namoz uchun 5 daqiqa oldin eslatma
    now = datetime.now(TZ)
    for p in prayer_order:
        pray_time_str = timings[p]  # misol: "05:40"
        pray_hour, pray_minute = map(int, pray_time_str.split(":"))
        pray_datetime = TZ.localize(datetime.combine(date.today(), time(pray_hour, pray_minute)))
        remind_datetime = pray_datetime - timedelta(minutes=5)
        delta = (remind_datetime - now).total_seconds()
        if delta > 0:
            text = f"⏰ {p} namozi 5 daqiqa qoldi!\nNamoz vaqti: {pray_time_str}"
            job_queue.run_once(send_prayer_reminder, delta, data={"chat_id": chat_id, "text": text})

    # Static eslatmalar: ertalab 6:00 va kech 19:30
    morning_time = TZ.localize(datetime.combine(date.today(), time(6, 0)))
    delta_morning = (morning_time - now).total_seconds()
    if delta_morning > 0:
        text = "🌅 Ertalabki eslatma: Bugungi namoz vaqtlarini tekshiring!"
        job_queue.run_once(send_prayer_reminder, delta_morning, data={"chat_id": chat_id, "text": text})

    evening_time = TZ.localize(datetime.combine(date.today(), time(19, 30)))
    delta_evening = (evening_time - now).total_seconds()
    if delta_evening > 0:
        text = "🌙 Kechki eslatma: Bugungi namoz vaqtlarini tekshiring!"
        job_queue.run_once(send_prayer_reminder, delta_evening, data={"chat_id": chat_id, "text": text})

# --- Komandalar ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    job_queue = context.application.job_queue
    schedule_prayers_for_chat(job_queue, chat_id)

    keyboard = [[InlineKeyboardButton("Bugungi namoz vaqtlarini ko‘rish", callback_data="today")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    text = (
        "ASSALOMU ALEYKUM!\n\n"
        f"Men {BOT_USERNAME} — Namoz vaqtlarini eslatib turadigan botman.\n"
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

    print("✅ Bot ishga tushdi va eslatmalarni kutmoqda...")
    app.run_polling()

if __name__ == "__main__":
    main()




