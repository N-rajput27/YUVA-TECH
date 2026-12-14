"""Telegram layer for Saathi. Run with:  python bot.py"""
import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler, ContextTypes,
                          MessageHandler, filters)

from saathi.brain import Saathi
from saathi.config import load_settings
from saathi.db import Database
from saathi.llm import make_llm

logging.basicConfig(level=logging.WARNING)
settings = load_settings()
brain = Saathi(Database(settings.db_path), make_llm(settings), settings)

COMMANDS = ["help", "goal", "goals", "task", "tasks", "done", "checkin", "mission",
            "language", "privacy", "delete", "teacher"]


def checkin_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton(str(n), callback_data=f"ci:{n}") for n in range(1, 6)]])


async def send_all(update: Update, replies, keyboard=False):
    for text in replies:
        await update.effective_message.reply_text(text)
    if keyboard:
        await update.effective_message.reply_text("1 2 3 4 5", reply_markup=checkin_keyboard())


async def on_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_all(update, brain.handle_command(update.effective_user.id, "start"))


async def on_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.effective_message.text or ""
    cmd = text.split()[0].split("@")[0].lstrip("/")
    args = " ".join(context.args or [])
    replies = await asyncio.to_thread(brain.handle_command, update.effective_user.id, cmd, args)
    wants_buttons = cmd == "checkin" and not args
    await send_all(update, replies, keyboard=wants_buttons)


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(update.effective_chat.id, ChatAction.TYPING)
    replies = await asyncio.to_thread(brain.handle_text, update.effective_user.id, update.effective_message.text)
    await send_all(update, replies)


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data and q.data.startswith("ci:"):
        replies = brain.save_checkin_button(q.from_user.id, int(q.data[3:]))
        for r in replies:
            await q.message.reply_text(r)


async def followup_job(context: ContextTypes.DEFAULT_TYPE):
    for uid, text, kind in await asyncio.to_thread(brain.due_followups):
        try:
            await context.bot.send_message(uid, text)
            if kind == "checkin":
                await context.bot.send_message(uid, "1 2 3 4 5", reply_markup=checkin_keyboard())
        except Exception as e:  # student may have blocked the bot
            print("Follow-up failed for", uid, e)


async def on_error(update, context: ContextTypes.DEFAULT_TYPE):
    print("Telegram error:", context.error)


def main():
    if not settings.telegram_token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN in your .env file first.")
    app = Application.builder().token(settings.telegram_token).build()
    app.add_handler(CommandHandler("start", on_start))
    app.add_handler(CommandHandler(COMMANDS, on_command))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_error_handler(on_error)
    app.job_queue.run_repeating(followup_job, interval=3600, first=60)   # check every hour
    print(f"Saathi bot is running (AI provider: {settings.llm_provider}) ...")
    app.run_polling()


if __name__ == "__main__":
    main()
