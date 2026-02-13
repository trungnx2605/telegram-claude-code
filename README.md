# Telegram Claude Code Bridge

Chat with Claude Code from Telegram when you're away from your computer.

## How It Works

This bot runs on your Mac and bridges Telegram to Claude Code CLI. It has two modes:

- **AI mode** — type normally and Claude AI processes your request (can read/write files, run commands, etc.)
- **Shell mode** — prefix with `!` to run raw shell commands and get direct output

## Setup

### 1. Create a Telegram Bot

1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the prompts
3. Copy the **bot token** (looks like `123456:ABC-DEF...`)

### 2. Get Your Telegram User ID

1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. It replies with your numeric user ID (this locks the bot so only you can use it)

### 3. Install Dependencies

```bash
cd ~/telegram-claude-bridge
pip3 install -r requirements.txt
```

If you use conda/anaconda, make sure you install in the right environment.

### 4. Configure

Copy the template and fill in your values:

```bash
cp start.sh start.local.sh
# Now edit start.local.sh with your actual credentials
```

Edit `start.local.sh` and fill in your values:

```bash
export TELEGRAM_BOT_TOKEN="your-bot-token-here"
export ALLOWED_USER_ID="your-numeric-user-id"
export CLAUDE_CMD="/Users/yourname/.claude/local/claude"
export CLAUDE_WORK_DIR="/path/to/your/project"
```

- `TELEGRAM_BOT_TOKEN` — from step 1
- `ALLOWED_USER_ID` — from step 2
- `CLAUDE_CMD` — full path to your `claude` binary (find it with `which claude` or check `~/.zshrc` for an alias)
- `CLAUDE_WORK_DIR` — the default folder Claude works in when the bot starts

### 5. Run

```bash
./start.local.sh
```

To keep it running in the background:

```bash
nohup ./start.local.sh &
```

## Usage

Open your bot on Telegram and start chatting.

### Bot Commands

| Command | What it does |
|---|---|
| `/start` | Show help message |
| `/new` | Reset Claude session (start fresh conversation) |
| `/cd /path/to/folder` | Change working directory |
| `/cd` | Show current working directory |
| `/status` | Show bot status, claude path, and working dir |

### Two Modes

**Shell mode** — prefix with `!` for raw commands:

```
!ls
!git status
!cat README.md
!grep "TODO" src/*.ts
!head -20 package.json
```

You get the exact terminal output, no AI interpretation.

**AI mode** — type normally to chat with Claude:

```
help me fix the login bug
create a new API endpoint for user profiles
explain what src/auth.ts does
refactor the database queries to use connection pooling
```

Claude can read files, write files, run commands — everything it can do in the terminal.

### Tips

- Use `!cat filename` to read files, not `!nano` or `!vim` (interactive editors don't work through Telegram)
- Use `/new` when switching to a different task so Claude starts with fresh context
- Use `/cd` to switch between projects without restarting the bot
- Long responses are automatically split into multiple messages
- Each Claude request has a 10-minute timeout; shell commands have 60 seconds

## Files

```
telegram-claude-bridge/
├── bot.py              # Main bot code
├── start.sh            # Startup script with configuration
├── requirements.txt    # Python dependencies
├── .env.example        # Example environment variables
└── README.md           # This file
```

## Security Notes

- Only your Telegram user ID can interact with the bot
- `--dangerously-skip-permissions` is enabled so Claude can act without confirmation prompts — be mindful of what you ask it to do
- The bot runs locally on your Mac using your local Claude Code authentication
- Do not share your `start.local.sh` file (it contains your bot token)
- The `start.sh` template is safe to commit, but `start.local.sh` with your real credentials is excluded from git
