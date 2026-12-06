# NSBE EVENTS AND VOLUNTEERING ORGANIZER BOT

This application helps NSBE members find events, register, sign up, and cancel registrations through Discord. Officers can manage events, view registrations, and publish saved events to Discord's Events panel.

This project consists of:

- A Relational Database: SQLite.
- API Server: FastAPI handles database operations.
- Discord Client: discord.py commands communicate with the API using HTTPX.


## Features

- View saved events and individual event details.
- Register a member using their Discord ID and display name.
- Sign up for an event or cancel a signup.
- Prevent duplicate member account and event registration.
- Restrict event management and attendee lists to the Officer role.
- Automatically delete associated signups when an event is deleted.
- Publish saved events to Discord Scheduled Events.
- Display messages for missing records, invalid input, and API connection errors.

## Setup

1. Install dependencies from project folder

py -m pip install -r requirements.txt

2. Create a Discord bot and install it in a test server with 'bot' and 'applications.commands'

3. Copy '.env.example' to '.env' and fill in your own settings:

DISCORD_TOKEN=your_bot_token
DISCORD_GUILD_ID=your_test_server_id
OFFICER_ROLE_ID=your_officer_role_id

Create an officer role and assign it to your testing account.
Enable Discord Developer Mode to copy server and role IDs

4. Start API from the project folder:

py -m uvicorn main:app --reload

5. Open a second terminal and start the bot:

py bot.py

Keep both programs running while testing Discord commands.

API Documentation: http://127.0.0.1:8000/docs

## Commands

Members:
/register,
/event,
/events,
/signup,
/cancel-signup

Officers:
/create-event,
/edit-event,
/delete-event,
/attendees,
/publish-event

