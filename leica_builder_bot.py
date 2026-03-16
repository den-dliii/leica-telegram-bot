import logging
import os
import tempfile
import re
from datetime import datetime

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = "8308354518:AAEuW6_ckEre-Hp5Q4lhD79w07bGsRAW-Vs"

logging.basicConfig(level=logging.INFO)

def format_name(name):
    name = name.strip()
    zeros = 16 - len(name)
    if zeros < 0:
        name = name[:16]
        zeros = 0
    return "+" + ("0" * zeros) + name

def format_coord(value):
    v = float(value.replace(",", "."))
    mm = int(round(v * 1000))
    return f"+{mm:016d}"

def convert_txt_to_gsi(content):

    lines = content.splitlines()
    result = []
    index = 0

    for line in lines:

        if not line.strip():
            continue

        parts = re.split(r"[;\t ]+", line.strip())

        if len(parts) < 4:
            continue

        name = parts[0]
        x = parts[1]
        y = parts[2]
        z = parts[3]

        name_field = format_name(name)

        x_field = format_coord(x)
        y_field = format_coord(y)
        z_field = format_coord(z)

        point_id = str(110001 + index).zfill(6)

        gsi_line = (
            f"*{point_id}{name_field} "
            f"81...0{y_field} "
            f"82...0{x_field} "
            f"83...0{z_field} "
        )

        result.append(gsi_line)

        index += 1

    return "\r\n".join(result) + "\r\n"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = (
        "Leica TXT → GSI bot\n\n"
        "Отправь TXT файл\n\n"
        "Формат строки:\n"
        "NAME X Y Z"
    )

    await update.message.reply_text(text)

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):

    document = update.message.document

    if not document.file_name.lower().endswith(".txt"):
        await update.message.reply_text("Отправь TXT файл")
        return

    file = await document.get_file()

    with tempfile.NamedTemporaryFile(delete=False) as tmp:

        await file.download_to_drive(tmp.name)

        with open(tmp.name, "r", encoding="utf-8") as f:
            content = f.read()

    gsi = convert_txt_to_gsi(content)

    date = datetime.now().strftime("%Y%m%d")

    output_name = document.file_name.replace(".txt", f"_{date}.gsi")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".gsi", mode="w", encoding="ascii") as out:

        out.write(gsi)
        path = out.name

    with open(path, "rb") as f:

        await update.message.reply_document(
            document=f,
            filename=output_name,
            caption="GSI готов"
        )

    os.unlink(tmp.name)
    os.unlink(path)

async def text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Отправь TXT файл")

def main():

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text))

    print("Leica bot started")

    app.run_polling()

if __name__ == "__main__":
    main()
