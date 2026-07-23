from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models, schemas


class EventNotFound(Exception):
    pass


class ParticipantNotFound(Exception):
    pass


class EventFull(Exception):
    pass


class AlreadyRegistered(Exception):
    pass


def create_event(db: Session, event_in: schemas.EventCreate) -> models.Event:
    event = models.Event(**event_in.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def list_events(db: Session) -> list[models.Event]:
    return db.query(models.Event).order_by(models.Event.date).all()


def get_event(db: Session, event_id: int) -> models.Event:
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if event is None:
        raise EventNotFound(f"Event {event_id} not found")
    return event


def registered_count(db: Session, event_id: int) -> int:
    return (
        db.query(func.count(models.Participant.id))
        .filter(models.Participant.event_id == event_id)
        .scalar()
    )


def register_participant(
    db: Session, event_id: int, participant_in: schemas.ParticipantCreate
) -> models.Participant:
    event = get_event(db, event_id)

    current = registered_count(db, event_id)
    if current >= event.capacity:
        raise EventFull(f"Event {event_id} is full")

    existing = (
        db.query(models.Participant)
        .filter(
            models.Participant.event_id == event_id,
            models.Participant.email == participant_in.email,
        )
        .first()
    )
    if existing is not None:
        raise AlreadyRegistered(
            f"{participant_in.email} is already registered for event {event_id}"
        )

    participant = models.Participant(event_id=event_id, **participant_in.model_dump())
    db.add(participant)
    db.commit()
    db.refresh(participant)
    return participant


def list_participants(
    db: Session, event_id: int, search: str | None = None
) -> list[models.Participant]:
    get_event(db, event_id)  # 404 if event missing

    query = db.query(models.Participant).filter(models.Participant.event_id == event_id)
    if search:
        like = f"%{search.lower()}%"
        query = query.filter(
            func.lower(models.Participant.name).like(like)
            | func.lower(models.Participant.email).like(like)
        )
    return query.order_by(models.Participant.name).all()


def check_in(db: Session, event_id: int, participant_id: int) -> models.Participant:
    get_event(db, event_id)  # 404 if event missing

    participant = (
        db.query(models.Participant)
        .filter(
            models.Participant.id == participant_id,
            models.Participant.event_id == event_id,
        )
        .first()
    )
    if participant is None:
        raise ParticipantNotFound(
            f"Participant {participant_id} not found for event {event_id}"
        )

    participant.checked_in = True
    db.commit()
    db.refresh(participant)
    return participant
