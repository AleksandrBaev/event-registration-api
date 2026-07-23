from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.database import Base, engine, get_db

# Create tables on startup (simple approach, no migration tool needed for this scope)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Event Registration API",
    description=(
        "REST API for a student club to manage events, register participants, "
        "enforce capacity limits, and check in attendees."
    ),
    version="1.0.0",
)


@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok"}


# ---------- Events ----------

@app.post(
    "/events",
    response_model=schemas.EventOut,
    status_code=status.HTTP_201_CREATED,
    tags=["events"],
)
def create_event(event_in: schemas.EventCreate, db: Session = Depends(get_db)):
    return crud.create_event(db, event_in)


@app.get("/events", response_model=list[schemas.EventOut], tags=["events"])
def list_events(db: Session = Depends(get_db)):
    return crud.list_events(db)


@app.get("/events/{event_id}", response_model=schemas.EventDetailOut, tags=["events"])
def get_event(event_id: int, db: Session = Depends(get_db)):
    try:
        event = crud.get_event(db, event_id)
    except crud.EventNotFound:
        raise HTTPException(status_code=404, detail="Event not found")

    count = crud.registered_count(db, event_id)
    return schemas.EventDetailOut(
        **schemas.EventOut.model_validate(event).model_dump(),
        registered_count=count,
        spots_left=event.capacity - count,
    )


# ---------- Participants ----------

@app.post(
    "/events/{event_id}/register",
    response_model=schemas.ParticipantOut,
    status_code=status.HTTP_201_CREATED,
    tags=["participants"],
)
def register_participant(
    event_id: int,
    participant_in: schemas.ParticipantCreate,
    db: Session = Depends(get_db),
):
    try:
        return crud.register_participant(db, event_id, participant_in)
    except crud.EventNotFound:
        raise HTTPException(status_code=404, detail="Event not found")
    except crud.EventFull:
        raise HTTPException(status_code=409, detail="Event is at full capacity")
    except crud.AlreadyRegistered:
        raise HTTPException(
            status_code=409, detail="This email is already registered for this event"
        )


@app.get(
    "/events/{event_id}/participants",
    response_model=list[schemas.ParticipantOut],
    tags=["participants"],
)
def list_participants(
    event_id: int, search: str | None = None, db: Session = Depends(get_db)
):
    try:
        return crud.list_participants(db, event_id, search)
    except crud.EventNotFound:
        raise HTTPException(status_code=404, detail="Event not found")


@app.post(
    "/events/{event_id}/checkin/{participant_id}",
    response_model=schemas.ParticipantOut,
    tags=["participants"],
)
def check_in(event_id: int, participant_id: int, db: Session = Depends(get_db)):
    try:
        return crud.check_in(db, event_id, participant_id)
    except crud.EventNotFound:
        raise HTTPException(status_code=404, detail="Event not found")
    except crud.ParticipantNotFound:
        raise HTTPException(status_code=404, detail="Participant not found")
