from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import Base, engine, get_database
from models import Event, Member, Signup


Base.metadata.create_all(bind=engine)

# API APPLICATION
app = FastAPI()

# information needed to create or edit an event
class EventData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)  # rejects fields containing only spaces
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    category: str = Field(min_length=1)
    date: str = Field(min_length=1)
    time: str = Field(min_length=1)
    location: str = Field(min_length=1)


class MemberData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)  # rejects fields containing only spaces
    discord_id: str = Field(min_length=1)
    name: str = Field(min_length=1)

class PublishedEvent(BaseModel):
    discord_event_id: str = Field(
        min_length=1,
        pattern=r"^[0-9]+$"
    )
    
class SignupInfo(BaseModel):
    member_id: int = Field(gt=0)
    event_id: int = Field(gt=0)                 # connects an existing member to an existing event

@app.get("/")
def home():
    return{"message": "NSBE Bot API is running!"}

#------- ENDPOINT---------
# create an event
@app.post("/events", status_code=201)

def create_event(
    event_data: EventData,
    database: Session = Depends(get_database)
):
    event = Event(
        title=event_data.title,
        description=event_data.description,
        category=event_data.category,
        date=event_data.date,
        time=event_data.time,
        location=event_data.location,
    )

    database.add(event)
    database.commit()
    database.refresh(event)

    return event

# read all events
@app.get("/events")
def get_events(
    database: Session = Depends(get_database)
):
    events = database.query(Event).all()

    return events

# read just one event

@app.get("/events/{event_id}")
def get_event(
    event_id: int,
    database: Session = Depends(get_database)
):
    event = database.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="EVENT NOT FOUND"
        )
    return event


# update an event
@app.put("/events/{event_id}")
def update_event(
    event_id: int,
    event_data: EventData,
    database: Session = Depends(get_database)
):
    event = database.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="EVENT NOT FOUND"
        )

    event.title = event_data.title
    event.description = event_data.description
    event.category = event_data.category
    event.date = event_data.date
    event.time = event_data.time
    event.location = event_data.location

    database.commit()
    database.refresh(event)
    return event

# delete an event
@app.delete("/events/{event_id}")
def delete_event(
    event_id: int,
    database: Session = Depends(get_database)
):
    event = database.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="EVENT NOT FOUND"
        )

    database.delete(event)
    database.commit()

    return{"message": "Event deleted successfully"}


# register a member
@app.post("/members", status_code=201)
def create_member(
    member_data: MemberData, 
    database: Session = Depends(get_database)
):
    member = Member(
        discord_id=member_data.discord_id,
        name=member_data.name
    )

    database.add(member)

    try:
        database.commit()

    except IntegrityError:
        database.rollback()

        raise HTTPException(
            status_code=409,
            detail="This Discord account is already registered"
        )

    database.refresh(member)
    return(member)


# view all members
@app.get("/members")
def get_members(
    database: Session = Depends(get_database)
):
    members = database.query(Member).all()
    return members


# view one member using their database ID
@app.get("/members/{member_id}")
def get_member(
    member_id: int,
    database: Session = Depends(get_database)
):
    member = database.get(Member, member_id)

    if member is None:
        raise HTTPException(
            status_code=404,
            detail="MEMBER NOT FOUND"
        )
    
    return member 

# register a member for an event
@app.post("/signups", status_code=201)
def create_signup(
    signup_info: SignupInfo,
    database: Session = Depends(get_database)
):
    member = database.get(Member, signup_info.member_id)

    if member is None:
        raise HTTPException(
            status_code=404,
            detail="MEMBER NOT FOUND"
        )
    event = database.get(Event, signup_info.event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="EVENT NOT FOUND"
        )
    signup = Signup(
        member_id=signup_info.member_id,
        event_id=signup_info.event_id
    )

    database.add(signup)
    try:
        database.commit()
    except IntegrityError:
        database.rollback()

        raise HTTPException(
            status_code=409,
            detail="This member is already registered for this event"
        )

    database.refresh(signup)

    return signup

@app.get("/members/discord/{discord_id}")
def get_member_by_discord(
    discord_id: str,
    database: Session = Depends(get_database)
):
    member = database.query(Member).filter(
        Member.discord_id == discord_id
    ).first()

    if member is None:
        raise HTTPException(
            status_code= 404, 
            detail="Please use /register before signing up"
        )
    return member

# cancel a registration 
@app.delete("/signups/{signup_id}")
def delete_signup(
    signup_id: int,
    database: Session = Depends(get_database)
):
    signup = database.get(Signup, signup_id)

    if signup is None:
        raise HTTPException(
            status_code=404,
            detail="Registration Not Found"
        )

    database.delete(signup)
    database.commit()

    return{"message": "Registration canceled successfully"}

# cancel a member's registration for a specific event
@app.delete("/events/{event_id}/signups/{member_id}")
def cancel_event_signup(
    event_id: int,
    member_id: int,
    database: Session = Depends(get_database)
):
    event = database.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="EVENT NOT FOUND"
        )

    signup = database.query(Signup).filter(
        Signup.event_id == event_id,
        Signup.member_id == member_id
    ).first()

    if signup is None:
        raise HTTPException(
            status_code=404,
            detail="You are not registered for this event."
        )

    database.delete(signup)
    database.commit()

    return{"message": "Registration canceled successfully"}

# view members registered for an event
@app.get("/events/{event_id}/attendees")
def get_attendees(
    event_id: int,
    database: Session = Depends(get_database)
):
    event = database.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="EVENT NOT FOUND"
        )

    results = (
        database.query(Signup, Member)
        .join(Member, Signup.member_id == Member.id)
        .filter(Signup.event_id == event_id)
        .all()
    )

    attendees = []

    for signup, member in results:
        attendees.append({
            "signup_id": signup.id,
            "member_id": member.id,
            "name": member.name,
        })

    return attendees

# save the Discord ID after publishing an event
@app.post("/events/{event_id}/publication")
def save_publication(
    event_id: int,
    publication: PublishedEvent,
    database: Session = Depends(get_database)
):
    event = database.get(Event, event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="EVENT NOT FOUND"
        )

    if event.discord_event_id is not None:
        raise HTTPException(
            status_code=409,
            detail="This event has already been published."
        )

    event.discord_event_id = publication.discord_event_id

    try:
        database.commit()
    except IntegrityError:
        database.rollback()
        raise HTTPException(
            status_code=409,
            detail="This Discord event is already linked to another event."
        )

    database.refresh(event)
    return event