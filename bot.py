import sys
import os
import re
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

BOT_TOKEN = os.environ.get("BOT_TOKEN")
URL_RE = re.compile(r"https?://\S+")

class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, *args):
        pass

threading.Thread(
    target=lambda: HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), _HealthHandler).serve_forever(),
    daemon=True,
).start()

def _download_media(url: str, out_dir: str) -> str:
    out_tmpl = os.path.join(out_dir, "%(title).60s.%(ext)s")
    cmd = [
        sys.executable, "-m", "yt_dlp",

        "--no-playlist",
        "--merge-output-format", "mp4",
        "-f", "bv*+ba/b",
        "-o", out_tmpl,
        url,
    ]
    subprocess.run(cmd, check=True, timeout=180)
    files = [
        os.path.join(out_dir, f)
        for f in os.listdir(out_dir)
        if not f.endswith((".part", ".ytdl"))
    ]
    if not files:
        raise RuntimeError("لم يتم العثور على ملف محمّل")
    return max(files, key=os.path.getsize)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg or not msg.text:
        return
    match = URL_RE.search(msg.text)
    if not match:
        return

    url = match.group(0).rstrip(").,]")
    status = await msg.reply_text("جاري التحميل...")
    tmp_dir = tempfile.mkdtemp(prefix="dl_")
    try:
        file_path = _download_media(url, tmp_dir)
        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if size_mb > 49:
            await status.edit_text("حجم الملف أكبر من حد تيليجرام المجاني (تقريباً 50MB).")
            return
        with open(file_path, "rb") as f:
            if file_path.lower().endswith((".mp4", ".mov", ".mkv", ".webm")):
                await msg.reply_video(video=f)
            else:
                await msg.reply_document(document=f)
        await status.delete()
    except Exception as e:
        await status.edit_text(f"ما قدرت أحمّل الرابط: {e}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود في متغيرات البيئة")
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()

if __name__ == "__main__":
    main()
