import os
from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
import httpx
from dotenv import load_dotenv

# read seetings from the .env file beside boy.py
load_dotenv(Path(__file__).resolve().parent / ".env")                   # reads private settings

TOKEN = os.getenv("DISCORD_TOKEN")
SERVER_ID = os.getenv("DISCORD_GUILD_ID")
OFFICER_ROLE_ID = int(os.getenv("OFFICER_ROLE_ID", "0"))

if not TOKEN or not SERVER_ID:
    raise ValueError(
        "Add DISCORD_TOKEN and DISCORD_GUILD_ID to your .env file"
    )

TEST_SERVER = discord.Object(id=int(SERVER_ID))

API_URL = "http://127.0.0.1:8000"

# create a Discord client 
class NSBEBot(discord.Client):
    def __init__(self):
        super().__init__(
            intents=discord.Intents.default(),
            allowed_mentions=discord.AllowedMentions.none()
        )

        self.tree = app_commands.CommandTree(self)                      # holds slash commands

    async def setup_hook(self):
        # register commands to the server
        self.tree.copy_global_to(guild=TEST_SERVER)
        await self.tree.sync(guild=(TEST_SERVER))

    async def on_ready(self):
        print(f"Bot connected as {self.user}")


bot = NSBEBot()

# send requests to the API and handle common errors (helper)
async def api_requests(method, path, data=None):
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.request(
                method, 
                f"{API_URL}{path}",
                json=data
            )

    except httpx.RequestError:
        raise ValueError("Cannot connect to the API.")

    if response.status_code == 204:
        return None
    
    try:
        result = response.json()
    except ValueError:
        raise ValueError(
            "The API returned an unexpected response. "
            "Check the FastAPI Terminal."
        )
    if response.is_error:
        detail = (
            result.get("detail")
            if isinstance(result, dict)
            else None
        )

        if not isinstance(detail, str):
            detail = "Request failed. Check your input."

        raise ValueError(detail)
    
    return result


# retrieve saved events from the API
@bot.tree.command(
    name="events",
    description="View Chapter Events"
)
@app_commands.guild_only()
async def events(interaction: discord.Interaction):
    # acknowledge the command while waiting for API
    await interaction.response.defer(
        ephemeral=True,
        thinking=True
    )

    try:
        event_list = await api_requests("GET", "/events")
    except ValueError as error:
        await interaction.followup.send(str(error))
        return

    if not event_list:
        await interaction.followup.send(
            "There are no saved events yet."
        )
        return

    # build formatted card with event information
    embed = discord.Embed(
        title="NSBE Chapter Events",
        color=discord.Color.gold()
    )

    # add event to card
    for event in event_list[:10]:
        embed.add_field(
            name=f"#{event['id']} - {event['title'][:200]}",
            value=(
                f"Date: {event['date'][:20]}\n"
                f"Time: {event['time'][:20]}\n"
                f"Location: {event['location'][:200]}\n"
            ),
            inline=False
        )

    embed.set_footer(
        text="Showing up to 10 saved events"
    )

    await interaction.followup.send(embed=embed)

@bot.tree.command(
    name="event",
    description="View details of a specific event"
)
@app_commands.guild_only()
async def view_event(
    interaction: discord.Interaction,
    event_id: int
):
    await interaction.response.defer(
        ephemeral=True,
        thinking=True
    )

    try:
        event = await api_requests(
            "GET", f"/events/{event_id}"
        )
    except ValueError as error:
        await interaction.followup.send(str(error))
        return


    embed = discord.Embed(
        title=event["title"][:200],
        description=event["description"][:4000],
        color=discord.Color.gold()
    )

    embed.add_field(
        name="Category",
        value=event["category"][:200],
        inline=False
    )

    embed.add_field(
        name="Date",
        value=event["date"][:100],
        inline=True
    )

    embed.add_field(
        name="Time",
        value=event["time"][:100],
        inline=True
    )

    embed.add_field(
        name="Location",
        value=event["location"][:1000],
        inline=False
    )

    embed.set_footer(text=f"Event ID: {event['id']}")

    await interaction.followup.send(embed=embed)   


# register for an event 

@bot.tree.command(
    name="register",
    description="Register"
)
@app_commands.guild_only()
async def register(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    try:
        member = await api_requests("POST", "/members", {
            "discord_id": str(interaction.user.id),
            "name": interaction.user.display_name
        })

        message =f"You are registered, {member['name']}!"

    except ValueError as error:
        message = str(error)

    await interaction.followup.send(message)

# signup for an event

@bot.tree.command(
    name="signup",
    description="Sign up for a chapter event"
)
@app_commands.guild_only()
async def signup(
    interaction: discord.Interaction,
    event_id: int
):
    await interaction.response.defer(ephemeral=True)

    try:
        member = await api_requests(
            "GET", f"/members/discord/{interaction.user.id}"
        )

        # register database member ID for the event
        await api_requests("POST", "/signups", {
            "member_id": member["id"],
            "event_id" : event_id
        })

        message = f"You are registered for event #{event_id}"

    except ValueError as error:
        message = str(error)

    await interaction.followup.send(message)

# cancel a signup

@bot.tree.command(
    name="cancel-signup",
    description="Cancel your registration for an event"
)
@app_commands.guild_only()
async def cancel_signup(
    interaction: discord.Interaction,
    event_id: int
):
    await interaction.response.defer(ephemeral=True)

    try:
        member = await api_requests(
            "GET",
            f"/members/discord/{interaction.user.id}"
        )

        result = await api_requests(
            "DELETE",
            f"/events/{event_id}/signups/{member['id']}"
        )

        message = result["message"]

    except ValueError as error:
        message = str(error)

    await interaction.followup.send(message)

# create an event: Officers only

@bot.tree.command(
    name="create-event",
    description="Officer: create a chapter event"
)
@app_commands.guild_only()
async def create_event(
    interaction: discord.Interaction,
    title: str,
    description: str,
    category: str,
    date: str,
    time: str,
    location: str,
):
    await interaction.response.defer(ephemeral=True)

    is_officer = any(
        role.id == OFFICER_ROLE_ID
        for role in interaction.user.roles
    )

    if not is_officer:
        await interaction.followup.send(
            "Only Chapter Officers can create events."
        )
        return

    try: 
        event = await api_requests("POST", "/events", {
            "title": title,
            "description": description,
            "category": category,
            "date": date,
            "time": time,
            "location": location,
        })

        message = (
            f"Created event #{event['id']}: {event['title']}"
        )

    except ValueError as error:
        message = str(error)

    await interaction.followup.send(message)


# view attendees
@bot.tree.command(
    name="attendees",
    description="Officers: view registration for an event"
)
@app_commands.guild_only()
async def attendees(
    interaction: discord.Interaction,
    event_id: int
):
    await interaction.response.defer(ephemeral=True)

    if not is_officer(interaction):
        await interaction.followup.send("Only Chapter Offciers can view attendees.")
        return

    try:
        members = await api_requests(
            "GET", f"/events/{event_id}/attendees"
        )

        if not members:
            message = "Nobody has signed up for this event yet."
        else:
            names = "\n".join(
                f". {member['name'][:80]}"
                for member in members[:20]
            )
            message = (
                f"**Attendees for event #{event_id}**\n"
                f"{names}\n\nTotal registrations: {len(members)}"
            )

            if len(members) > 20:
                message += "\nShowing the first 20 attendees."

    except ValueError as error:
        message = str(error)

    await interaction.followup.send(message)


# edit an event
@bot.tree.command(
        name="edit-event",
        description="Officers: update an event"
)
@app_commands.guild_only()
async def edit_event(
    interaction: discord.Interaction,
    event_id: int,
    title: str | None = None,
    description: str | None = None,
    category: str | None = None,
    date: str | None = None,
    time: str | None = None,
    location: str | None = None,
):
    await interaction.response.defer(ephemeral=True)

    if not is_officer(interaction):
        await interaction.followup.send("Only Chapter Officers can edit an event.")
        return

    changes = {
        field: value
        for field, value in {
            "title": title,
            "description": description,
            "category": category,
            "date": date,
            "time": time,
            "location": location,
        }.items()
        if value is not None
    }

    if not changes:
        await interaction.followup.send("Choose at least one field to update.")
        return

    try:
        event = await api_requests("GET", f"/events/{event_id}")
        data = {
            field: event[field]
            for field in (
                "title", "description", "category", "date", "time", "location"
            )
        }
        data.update(changes)

        await api_requests("PUT", f"/events/{event_id}", data)
        message = f"Updated event #{event_id}."

    except ValueError as error:
        message = str(error)

    await interaction.followup.send(message)


# delete an event
@bot.tree.command(
    name="delete-event",
    description="Officers: delete an event and its registrations"
)
@app_commands.guild_only()
async def delete_event(
    interaction: discord.Interaction,
    event_id: int,
    confirm: bool = False
):
    await interaction.response.defer(ephemeral=True)

    if not is_officer(interaction):
        await interaction.followup.send("Only Chapter Officers can delete events.")
        return

    if not confirm:
        await interaction.followup.send(
            "Deleting an event also deletes its registrations. "
            "Run this command with confirm:True to continue."
        )
        return

    try:
        result = await api_requests(
            "DELETE", f"/events/{event_id}"
        )
        message = result["message"]

    except ValueError as error:
        message = str(error)

    await interaction.followup.send(message)


# helper to check officer role
def is_officer(interaction: discord.Interaction):
    return (
        isinstance(interaction.user, discord.Member)
        and any(
            role.id == OFFICER_ROLE_ID
            for role in interaction.user.roles
        )
    )

@bot.tree.command(
    name="publish-event",
    description="Officers: publish a saved event to Discord Events"
)
@app_commands.guild_only()
async def publish_event(
    interaction: discord.Interaction,
    event_id: int,
    duration_mins: app_commands.Range[int, 1, 1440] = 120
):
    await interaction.response.defer(ephemeral=True)

    if not is_officer(interaction):
        await interaction.followup.send(
            "Only Chapter Officers can publish events."
        )
        return

    published = None

    try:
        event = await api_requests("GET", f"/events/{event_id}")

        if event["discord_event_id"] is not None:
            raise ValueError("This event has already been published.")

        event_time = event["time"].replace(" ", "").upper()

        try: 
            parsed_time = datetime.strptime(event_time, "%I:%M%p").time()
        except ValueError:
            parsed_time = datetime.strptime(event_time, "%H:%M").time()

        start = datetime.combine(
            datetime.strptime(event["date"], "%Y-%m-%d").date(),
            parsed_time,
            tzinfo=ZoneInfo("America/New_York")
        ).astimezone(timezone.utc)

        if start <= datetime.now(timezone.utc):
            raise ValueError("The event must start in the future.")

        published = await interaction.guild.create_scheduled_event(
            name=event["title"],
            description=event["description"],
            start_time=start,
            end_time=start + timedelta(minutes=duration_mins),
            entity_type=discord.EntityType.external,
            privacy_level=discord.PrivacyLevel.guild_only,
            location=event["location"]
        )

        await api_requests(
            "POST", f"/events/{event_id}/publication",
            {"discord_event_id": str(published.id)}
        )
        message = f"Published event #{event_id} to Discord Events!"

    except ValueError as error:
        if published is not None:
            message = (
                f"Discord event {published.id} was created, "
                f"but its ID could not be saved: {error}\n"
                "Delete that Discord copy before retrying."
            )
        else:
            message = (
                f"{error}\n"
                "For dates/times, use 2026-12-04 and 5:00PM or 17:00."
            )


    except discord.Forbidden:
        message = "The bot needs permissions to create Discord events."
    except discord.HTTPException:
        message = " Discord could not create the event. Check its details."

    await interaction.followup.send(message)

# log in 
bot.run(TOKEN)

