import os
import logging
import discord
from discord.ext import commands
from flask import Flask
from threading import Thread

log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

app = Flask('')

@app.route('/')
def home():
    return "Bot is Online", 200

def run():
    app.run(host='0.0.0.0', port=5000, threaded=True, use_reloader=False)

def keep_alive():
    t = Thread(target=run, daemon=True)
    t.start()

TOKEN = os.environ.get("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN environment variable is not set.")

OWNER_ID = 869166217997484043
ALLOWED_CHANNEL_ID = 1490638316562022461
TRUSTED_USERS = [869166217997484043]
SELECTED_GO_ID = None

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)


class BroadcastModal(discord.ui.Modal, title="انشاء رسالة برودكاست"):
    msg = discord.ui.TextInput(label="نص الرسالة", style=discord.TextStyle.paragraph)
    link = discord.ui.TextInput(label="رابط الزر (اختياري)", required=False)
    btn_name = discord.ui.TextInput(label="اسم الزر", required=False, default="دخول")

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message("جاري الارسال...", ephemeral=True)
        count = 0
        for member in interaction.guild.members:
            if member.bot:
                continue
            try:
                desc = f"هلا {member.mention}\n\n{self.msg.value}"
                if SELECTED_GO_ID:
                    desc += f"\n\nالتوجه: <#{SELECTED_GO_ID}>"
                emb = discord.Embed(description=desc, color=0x2b2d31)
                view = discord.ui.View()
                if self.link.value:
                    view.add_item(discord.ui.Button(label=self.btn_name.value, url=self.link.value))
                await member.send(embed=emb, view=view)
                count += 1
            except Exception:
                continue
        await interaction.followup.send(f"تم الارسال لـ {count} عضو", ephemeral=True)


class ControlPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="ارسال رسالة", style=discord.ButtonStyle.primary)
    async def b1(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(BroadcastModal())

    @discord.ui.button(label="ادارة الثقة", style=discord.ButtonStyle.secondary)
    async def b2(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != OWNER_ID:
            return await interaction.response.send_message("هذا الخيار للمالك فقط", ephemeral=True)

        select = discord.ui.UserSelect(placeholder="اختر العضو للتوثيق")

        async def cb(inter):
            uid = select.values[0].id
            if uid not in TRUSTED_USERS:
                TRUSTED_USERS.append(uid)
                await inter.response.send_message(f"تمت اضافة {select.values[0].name} للثقة", ephemeral=True)
            else:
                await inter.response.send_message("العضو موثق بالفعل", ephemeral=True)

        select.callback = cb
        v = discord.ui.View()
        v.add_item(select)
        await interaction.response.send_message("حدد العضو:", view=v, ephemeral=True)

    @discord.ui.button(label="تحديد الروم", style=discord.ButtonStyle.success)
    async def b3(self, interaction: discord.Interaction, button: discord.ui.Button):
        select = discord.ui.ChannelSelect(placeholder="اختر روم التوجه")

        async def cb(inter):
            global SELECTED_GO_ID
            SELECTED_GO_ID = select.values[0].id
            await inter.response.send_message("تم تحديد الروم بنجاح", ephemeral=True)

        select.callback = cb
        v = discord.ui.View()
        v.add_item(select)
        await interaction.response.send_message("حدد الروم:", view=v, ephemeral=True)

    @discord.ui.button(label="اغلاق اللوحة", style=discord.ButtonStyle.danger)
    async def b4(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="تم اغلاق اللوحة", embed=None, view=None)


@bot.event
async def on_ready():
    print(f"البوت شغال: {bot.user}")


@bot.event
async def on_message(message):
    if message.author.bot:
        return
    if bot.user.mentioned_in(message) and message.channel.id == ALLOWED_CHANNEL_ID:
        if message.author.id in TRUSTED_USERS:
            emb = discord.Embed(title="لوحة التحكم", description="اختر العملية المطلوبة", color=0x5865f2)
            await message.reply(embed=emb, view=ControlPanel())
        else:
            await message.reply("عذراً، أنت لست ضمن قائمة الموثوقين لاستخدام البوت.")

    await bot.process_commands(message)


keep_alive()
bot.run(TOKEN)
