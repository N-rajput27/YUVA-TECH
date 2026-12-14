from gemini import get_ai_response
import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hello! Welcome to AI  Mentor.")

async def reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_message = update.message.text

    try:
        ai_reply = await get_ai_response(user_message)
        await update.message.reply_text(ai_reply)
    except Exception as e:
        print("Gemini Error:", e)
        await update.message.reply_text("Sorry, something went wrong. Please try again.")

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply))

print("AI  Mentor bot is running...")
app.run_polling()
