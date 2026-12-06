from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

# connect to the SQLite database
engine = create_engine(
    "sqlite:///.nsbe.db", connect_args={"check_same_thread": False}
)

@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, connection_record):
    connection.execute("PRAGMA foreign_keys=ON")

# create database sessions
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)

# database models will inherit from Base
Base = declarative_base()

# give an API endpoint a session, then close it afterward
def get_database():
    database = SessionLocal()

    try:
        yield database
    finally:
        database.close()

