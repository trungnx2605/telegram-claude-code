#!/bin/bash
# Start the Telegram-Claude bridge bot
# Edit the variables below before first run.

export TELEGRAM_BOT_TOKEN="TELEGRAM_BOT_TOKEN"
export ALLOWED_USER_ID="TELEGRAM_USER_ID"
export CLAUDE_CMD="/Users/YOUR_USERNAME/.claude/local/claude"
export CLAUDE_WORK_DIR="/Users/YOUR_USERNAME/Documents/GitHub/YOUR_PROJECT_NAME"

cd "$(dirname "$0")"
/Users/YOUR_USERNAME/anaconda3/bin/python3 bot.py
