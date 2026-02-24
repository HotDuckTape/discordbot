import discord
from discord.ext import commands
from discord import app_commands
import os

TOKEN = os.getenv("TOKEN")

# ===== CONFIG =====
APPLICATION_REVIEW_CHANNEL = 1234567890123
TICKET_CATEGORY_ID = 1234567890123

ADMIN_ROLE_ID = 1234567890123
DEV_ROLE_ID = 1234567890123
STAFF_ROLE_ID = 1234567890123
# ==================

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree


# =========================
# EMBED STYLE
# =========================
def clean_embed(title, description, color=discord.Color.blurple()):
    return discord.Embed(title=title, description=description, color=color)


# =========================
# KINGDOM APPLICATION MODAL
# =========================
class KingdomModal(discord.ui.Modal, title="Kingdom Application"):
    mc = discord.ui.TextInput(label="Minecraft Username")
    age = discord.ui.TextInput(label="Age")
    name = discord.ui.TextInput(label="Kingdom Name")
    coords = discord.ui.TextInput(label="Starting Coordinates")
    lore = discord.ui.TextInput(label="Kingdom Lore", style=discord.TextStyle.paragraph)
    info = discord.ui.TextInput(label="Additional Info", required=False)

    async def on_submit(self, interaction: discord.Interaction):
        channel = bot.get_channel(APPLICATION_REVIEW_CHANNEL)

        embed = clean_embed(
            "New Kingdom Application",
            f"Applicant: {interaction.user.mention}",
            discord.Color.green()
        )
        embed.add_field(name="Minecraft", value=self.mc)
        embed.add_field(name="Age", value=self.age)
        embed.add_field(name="Kingdom", value=self.name)
        embed.add_field(name="Coords", value=self.coords)
        embed.add_field(name="Lore", value=self.lore, inline=False)
        embed.add_field(name="Info", value=self.info or "None", inline=False)

        await channel.send(embed=embed, view=ReviewView(interaction.user))
        await interaction.response.send_message("Application submitted!", ephemeral=True)


# =========================
# REVIEW BUTTONS
# =========================
class ReviewView(discord.ui.View):
    def __init__(self, user):
        super().__init__(timeout=None)
        self.user = user

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_private_channel(interaction.guild, self.user, "accepted")
        await interaction.response.send_message("Accepted.")

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_private_channel(interaction.guild, self.user, "declined")
        await interaction.response.send_message("Declined.")


# =========================
# TICKET MODAL
# =========================
class TicketModal(discord.ui.Modal):
    def __init__(self, title):
        super().__init__(title=title)
        self.mc = discord.ui.TextInput(label="Minecraft Username")
        self.kingdom = discord.ui.TextInput(label="Kingdom")
        self.issue = discord.ui.TextInput(label="Problem / Issue", style=discord.TextStyle.paragraph)

        self.add_item(self.mc)
        self.add_item(self.kingdom)
        self.add_item(self.issue)

    async def on_submit(self, interaction: discord.Interaction):
        await create_ticket_channel(interaction.guild, interaction.user, self.title)
        await interaction.response.send_message("Ticket created!", ephemeral=True)


# =========================
# TICKET BUTTONS
# =========================
class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Bug Report", style=discord.ButtonStyle.danger)
    async def bug(self, interaction, button):
        await interaction.response.send_modal(TicketModal("Bug Report"))

    @discord.ui.button(label="Player Report", style=discord.ButtonStyle.primary)
    async def player(self, interaction, button):
        await interaction.response.send_modal(TicketModal("Player Report"))

    @discord.ui.button(label="General Issue", style=discord.ButtonStyle.secondary)
    async def general(self, interaction, button):
        await interaction.response.send_modal(TicketModal("General Issue"))


# =========================
# CHANNEL FUNCTIONS
# =========================
async def create_private_channel(guild, user, status):
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        user: discord.PermissionOverwrite(read_messages=True, send_messages=True)
    }

    staff_role = guild.get_role(STAFF_ROLE_ID)
    if staff_role:
        overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True)

    channel = await guild.create_text_channel(
        name=f"application-{user.name}",
        overwrites=overwrites
    )

    await channel.send(embed=clean_embed("Application Result", f"Your application was **{status}**."))


async def create_ticket_channel(guild, user, ticket_type):
    category = guild.get_channel(TICKET_CATEGORY_ID)

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        user: discord.PermissionOverwrite(read_messages=True)
    }

    roles = []
    if ticket_type == "Bug Report":
        roles = [ADMIN_ROLE_ID, DEV_ROLE_ID]
    elif ticket_type == "Player Report":
        roles = [ADMIN_ROLE_ID]
    else:
        roles = [STAFF_ROLE_ID]

    for r in roles:
        role = guild.get_role(r)
        if role:
            overwrites[role] = discord.PermissionOverwrite(read_messages=True)

    channel = await guild.create_text_channel(
        name=f"{ticket_type.lower()}-{user.name}",
        category=category,
        overwrites=overwrites
    )

    await channel.send(embed=clean_embed("Ticket Created", f"{user.mention} Support will assist you."))


# =========================
# SLASH COMMANDS
# =========================

# Staff check
def is_staff(interaction: discord.Interaction):
    return any(role.id == STAFF_ROLE_ID for role in interaction.user.roles)


@tree.command(name="announce", description="Send an announcement")
@app_commands.check(is_staff)
async def announce(interaction: discord.Interaction, message: str):
    await interaction.response.send_message(embed=clean_embed("Announcement", message, discord.Color.gold()))


@tree.command(name="kingdom_panel", description="Post kingdom application panel")
@app_commands.check(is_staff)
async def kingdom_panel(interaction: discord.Interaction):
    view = discord.ui.View()
    button = discord.ui.Button(label="Apply for Kingdom", style=discord.ButtonStyle.success)

    async def callback(i):
        await i.response.send_modal(KingdomModal())

    button.callback = callback
    view.add_item(button)

    await interaction.response.send_message(embed=clean_embed("Kingdom Applications", "Click below to apply."), view=view)


@tree.command(name="ticket_panel", description="Post ticket panel")
@app_commands.check(is_staff)
async def ticket_panel(interaction: discord.Interaction):
    await interaction.response.send_message(embed=clean_embed("Support Tickets", "Choose a ticket type below."), view=TicketView())


# =========================
@bot.event
async def on_ready():
    await tree.sync()
    print(f"Logged in as {bot.user}")

bot.run(TOKEN)