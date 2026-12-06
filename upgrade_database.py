from sqlalchemy import inspect
from database import engine

columns = inspect(engine).get_columns("events")

if any(column["name"] == "discord_event_id" for column in columns):
    print("The column already exists.")
else:
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE events ADD COLUMN discord_event_id VARCHAR"
        )
        connection.exec_driver_sql(
            "CREATE UNIQUE INDEX uq_events_discord_event_id "
            "ON events (discord_event_id)"
        )

    print("Discord event ID column added.")