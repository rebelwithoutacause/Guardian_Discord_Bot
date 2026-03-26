import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import os
from dotenv import load_dotenv

# ── CONFIG ──────────────────────────────────────────────────────────────────
# Create a .env file in the same folder with your credentials (see .env.example)
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
WELCOME_CHANNEL_NAME = os.getenv("WELCOME_CHANNEL", "general")
# ─────────────────────────────────────────────────────────────────────────────

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree


@bot.event
async def on_ready():
    await tree.sync()
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.listening,
        name="/help for commands"
    ))
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")


@bot.event
async def on_member_join(member: discord.Member):
    channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL_NAME)
    if channel:
        embed = discord.Embed(
            title=f"👋 Welcome, {member.display_name}!",
            description=(
                f"Hey {member.mention}, welcome to **{member.guild.name}**!\n\n"
                "Use `/help` to see what I can do."
            ),
            color=discord.Color.blurple()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)


@tree.command(name="help", description="Show all available commands")
async def help_cmd(interaction: discord.Interaction):
    embed = discord.Embed(title="📖 Bot commands", color=discord.Color.blurple())
    embed.add_field(name="/help",           value="Show this message", inline=False)
    embed.add_field(name="/ping",           value="Check bot latency", inline=False)
    embed.add_field(name="/search `query`", value="Search the web and get useful links", inline=False)
    embed.add_field(name="/ask `question`", value="Ask me anything (AI-powered)", inline=False)
    embed.add_field(name="/info",           value="Server information", inline=False)
    await interaction.response.send_message(embed=embed)


@tree.command(name="ping", description="Check the bot's response time")
async def ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f"🏓 Pong! Latency: **{latency}ms**")


@tree.command(name="info", description="Show server information")
async def info(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("❌ This command can only be used inside a server.", ephemeral=True)
        return
    embed = discord.Embed(title=f"ℹ️ {guild.name}", color=discord.Color.blurple())
    embed.add_field(name="Members",  value=guild.member_count, inline=True)
    embed.add_field(name="Channels", value=len(guild.text_channels), inline=True)
    embed.add_field(name="Owner",    value=guild.owner.mention if guild.owner else "Unknown", inline=True)
    embed.add_field(name="Created",  value=guild.created_at.strftime("%d %b %Y"), inline=True)
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    await interaction.response.send_message(embed=embed)


@tree.command(name="search", description="Search the web and get useful links")
@app_commands.describe(query="What do you want to search for?")
async def search(interaction: discord.Interaction, query: str):
    await interaction.response.defer()

    url = f"https://api.duckduckgo.com/?q={aiohttp.helpers.quote(query)}&format=json&no_html=1&skip_disambig=1"

    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            data = await resp.json(content_type=None)

    embed = discord.Embed(
        title=f"🔍 Search: {query}",
        url=f"https://duckduckgo.com/?q={aiohttp.helpers.quote(query)}",
        color=discord.Color.blurple()
    )

    abstract = data.get("AbstractText", "")
    if abstract:
        embed.description = abstract[:500] + ("…" if len(abstract) > 500 else "")
        if data.get("AbstractURL"):
            embed.add_field(name="Source", value=data["AbstractURL"], inline=False)
    else:
        embed.description = f"No instant answer found. [Click here to see full results](https://duckduckgo.com/?q={aiohttp.helpers.quote(query)})"

    topics = data.get("RelatedTopics", [])[:4]
    links = []
    for t in topics:
        if isinstance(t, dict) and t.get("FirstURL") and t.get("Text"):
            links.append(f"[{t['Text'][:60]}]({t['FirstURL']})")
    if links:
        embed.add_field(name="Related", value="\n".join(links), inline=False)

    await interaction.followup.send(embed=embed)


@tree.command(name="ask", description="Ask me anything — I'll answer using AI")
@app_commands.describe(question="Your question")
async def ask(interaction: discord.Interaction, question: str):
    await interaction.response.defer()

    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": "claude-haiku-4-5",
        "max_tokens": 1024,
        "system": "You are a helpful Discord bot assistant. Keep answers concise (under 1800 characters). Use plain text — no markdown headers.",
        "messages": [{"role": "user", "content": question}],
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=payload
            ) as resp:
                data = await resp.json()

        answer = data.get("content", [{}])[0].get("text", "Sorry, I couldn't get an answer.")
    except Exception as e:
        print("ASK ERROR:", e)
        answer = "Sorry, something went wrong."

    embed = discord.Embed(
        title=f"💬 {question[:100]}",
        description=answer[:1900],
        color=discord.Color.blurple()
    )
    embed.set_footer(text=f"Asked by {interaction.user.display_name}")
    await interaction.followup.send(embed=embed)


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    is_dm = isinstance(message.channel, discord.DMChannel)
    is_mentioned = bot.user in message.mentions

    if is_dm or is_mentioned:
        content = message.content.replace(f"<@{bot.user.id}>", "").strip()
        if not content:
            await message.channel.send("Hey! Ask me anything or use `/help` to see my commands.")
            return

        async with message.channel.typing():
            headers = {
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            }
            payload = {
                "model": "claude-haiku-4-5",
                "max_tokens": 1024,
                "system": "You are a friendly, helpful Discord bot. Keep replies short and conversational. No markdown headers.",
                "messages": [{"role": "user", "content": content}],
            }
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        "https://api.anthropic.com/v1/messages",
                        headers=headers,
                        json=payload
                    ) as resp:
                        data = await resp.json()

                reply = data.get("content", [{}])[0].get("text", "Sorry, something went wrong.")
            except Exception as e:
                print("CHAT ERROR:", e)
                reply = "Sorry, something went wrong."

        await message.reply(reply[:1900])

    await bot.process_commands(message)


bot.run(TOKEN)
