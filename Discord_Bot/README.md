# Guardian Discord Bot

A Discord bot with AI-powered chat, web search, and server management features.

## Features
- 💬 `/ask` — AI-powered answers using Claude
- 🔍 `/search` — Web search via DuckDuckGo
- 👋 Auto-welcome new members
- ℹ️ `/info` — Server information
- 🏓 `/ping` — Latency check
- 💬 Mention the bot or DM it for natural conversation

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/yourusername/guardian-bot
cd guardian-bot
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure credentials
Copy `.env.example` to `.env` and fill in your values:
```bash
cp .env.example .env
```

Edit `.env`:
```
DISCORD_TOKEN=your_discord_bot_token_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
WELCOME_CHANNEL=general
```

### 4. Enable Discord Intents
In the [Discord Developer Portal](https://discord.com/developers/applications):
- Go to your app → **Bot**
- Enable **Server Members Intent**
- Enable **Message Content Intent**

### 5. Run the bot
```bash
python bot.py
```

## Getting API Keys
- **Discord token**: [discord.com/developers/applications](https://discord.com/developers/applications) → Bot → Reset Token
- **Anthropic API key**: [console.anthropic.com](https://console.anthropic.com) → API Keys
