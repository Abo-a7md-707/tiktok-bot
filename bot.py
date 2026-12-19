import os
import re
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

BOT_TOKEN = os.environ.get("BOT_TOKEN")
TIKTOK_URL_RE = re.compile(r"https?://(?:www\.|vm\.|vt\.)?tiktok\.com/\S+")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""
    match = TIKTOK_URL_RE.search(text)
    if not match:
        await update.message.reply_text("أرسل رابط فيديو تيك توك.")
        return

    url = match.group(0)
    await update.message.reply_text("جاري المعالجة...")

    try:
        res = requests.get("https://www.tikwm.com/api/", params={"url": url}, timeout=20).json()
        video_url = (res.get("data") or {}).get("play")
        if not video_url:
            await update.message.reply_text("ما قدرت أجيب الفيديو، تأكد من الرابط.")
            return
        await update.message.reply_video(video=video_url)
    except Exception:
        await update.message.reply_text("حدث خطأ أثناء التحميل.")

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == "__main__":
    main()
