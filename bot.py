#!/usr/bin/env python3
"""
Telegram <-> Claude Code bridge bot.

Lets you chat with Claude Code from Telegram using headless mode (-p)
with session continuation (--continue) so context is preserved.
"""

import asyncio
import html
import logging
import os
import subprocess
import sys
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# --- Configuration ---
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "0"))
CLAUDE_CMD = os.environ.get("CLAUDE_CMD", "claude")
CLAUDE_WORK_DIR = os.environ.get("CLAUDE_WORK_DIR", str(Path.home()))

# Telegram message limit
TG_MAX_LENGTH = 4096

# Track whether we should continue an existing session or start fresh
session_started = False
# Current working directory (changeable via /cd)
current_work_dir = CLAUDE_WORK_DIR


def check_config():
    if not BOT_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN not set. See .env.example")
        sys.exit(1)
    if ALLOWED_USER_ID == 0:
        print("Error: ALLOWED_USER_ID not set. See .env.example")
        sys.exit(1)


def is_authorized(update: Update) -> bool:
    return update.effective_user is not None and update.effective_user.id == ALLOWED_USER_ID


def split_message(text: str, max_len: int = TG_MAX_LENGTH) -> list[str]:
    """Split a long message into chunks that fit Telegram's limit."""
    if len(text) <= max_len:
        return [text]
    chunks = []
    while text:
        if len(text) <= max_len:
            chunks.append(text)
            break
        # Try to split at a newline
        split_at = text.rfind("\n", 0, max_len)
        if split_at == -1:
            split_at = max_len
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    return chunks


def run_shell(command: str) -> str:
    """Run a raw shell command and return the output."""
    logger.info("Running shell: %s", command)
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
            cwd=current_work_dir,
        )
        output = result.stdout.strip()
        if result.stderr.strip():
            output += "\n" + result.stderr.strip()
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return "[Error] Command timed out after 60 seconds."


def run_claude(prompt: str, continue_session: bool = False) -> str:
    """Run claude CLI in headless mode and return the output."""
    cmd = [
        CLAUDE_CMD, "-p", prompt,
        "--output-format", "text",
        "--dangerously-skip-permissions",
    ]
    if continue_session:
        cmd.append("--continue")

    logger.info("Running claude: %s", " ".join(cmd))

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600,  # 10 minute timeout
            cwd=current_work_dir,
        )
        output = result.stdout.strip()
        if result.returncode != 0 and not output:
            output = f"[Error (exit {result.returncode})]\n{result.stderr.strip()}"
        return output or "(empty response)"
    except subprocess.TimeoutExpired:
        return "[Error] Claude timed out after 10 minutes."
    except FileNotFoundError:
        return (
            f"[Error] Could not find '{CLAUDE_CMD}'. "
            f"Set CLAUDE_CMD to the full path of your claude binary."
        )


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        await update.message.reply_text("Unauthorized.")
        return
    await update.message.reply_text(
        "Claude Code bridge is active.\n\n"
        "Prefix with ! for raw shell commands:\n"
        "  !ls\n"
        "  !cat file.txt\n"
        "  !git status\n\n"
        "No prefix = chat with Claude AI:\n"
        "  create a readme for this project\n\n"
        "Commands:\n"
        "/new - Start a fresh Claude session\n"
        "/cd <path> - Change working directory\n"
        "/status - Check bot status"
    )


async def cmd_new(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reset session so the next message starts a new Claude conversation."""
    if not is_authorized(update):
        return
    global session_started
    session_started = False
    await update.message.reply_text("Session reset. Next message starts a fresh conversation.")


async def cmd_cd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Change working directory."""
    if not is_authorized(update):
        return
    global current_work_dir
    args = " ".join(context.args) if context.args else ""
    if not args:
        await update.message.reply_text(f"Current dir: {current_work_dir}")
        return
    new_dir = os.path.expanduser(args)
    if not os.path.isabs(new_dir):
        new_dir = os.path.join(current_work_dir, new_dir)
    new_dir = os.path.realpath(new_dir)
    if os.path.isdir(new_dir):
        current_work_dir = new_dir
        await update.message.reply_text(f"Changed to: {current_work_dir}")
    else:
        await update.message.reply_text(f"Not a directory: {new_dir}")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return
    status = "active (continuing session)" if session_started else "active (next message starts new session)"
    await update.message.reply_text(
        f"Bot status: {status}\n"
        f"Claude cmd: {CLAUDE_CMD}\n"
        f"Work dir: {current_work_dir}"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        await update.message.reply_text("Unauthorized.")
        return

    global session_started
    text = update.message.text

    # Show typing indicator
    await update.message.chat.send_action("typing")

    loop = asyncio.get_event_loop()

    if text.startswith("!"):
        # Raw shell command
        command = text[1:].strip()
        if not command:
            await update.message.reply_text("Usage: !<command>\nExample: !ls -la")
            return
        response = await loop.run_in_executor(None, run_shell, command)
    else:
        # Claude AI chat
        response = await loop.run_in_executor(
            None, run_claude, text, session_started
        )
        session_started = True

    # Send response, splitting if needed
    chunks = split_message(response)
    for chunk in chunks:
        await update.message.reply_text(chunk)


def main():
    check_config()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("new", cmd_new))
    app.add_handler(CommandHandler("cd", cmd_cd))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot started. Listening for messages from user %s", ALLOWED_USER_ID)
    app.run_polling()


if __name__ == "__main__":
    main()
