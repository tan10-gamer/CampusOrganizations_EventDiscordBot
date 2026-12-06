from sqlalchemy import Column, ForeignKey, Integer, String, UniqueConstraint
from database import Base

class Member(Base):
    __tablename__ = "members"              # members information + Discord Id
    id = Column(Integer, primary_key=True)
    discord_id = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)

class Event(Base):
    __tablename__ = "events"                # event details

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    category = Column(String, nullable=False)
    date = Column(String, nullable=False)
    time = Column(String, nullable=False)
    location = Column(String, nullable=False)
    discord_event_id = Column(String, unique=True, nullable=True)

class Signup(Base):
    __tablename__ = "signups"                # shows members that registered for what events

    id = Column(Integer, primary_key=True)
    
    member_id = Column(
        Integer,
        ForeignKey("members.id", ondelete="CASCADE"),
        nullable=False
    )

    event_id = Column(
        Integer,
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("member_id", "event_id"),
    )
    
