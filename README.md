# Event Registration API

A REST API that lets a student club manage events, register participants, enforce
capacity limits, search attendees, and check people in at the door.

## Problem / Scenario

Student clubs organize events (workshops, meetups, talks) and currently manage
registration through spreadsheets or messaging apps. This leads to:

- no reliable way to prevent overbooking,
- no single source of truth for who is registered,
- manual, slow check-in at the event entrance.

This project provides a small backend service that solves those three problems
with a clean REST API.

## Users

- **Club organizers** — create events, view registration numbers, check people
  in at the door.
- **Participants** (via a future frontend or a registration form) — register
  for an event using name and email.

## Features

- Create and list events with a date and a capacity limit.
- Register a participant for an event.
  - Registration is rejected once the event is full (`409 Conflict`).
  - Duplicate registration with the same email for the same event is rejected.
- View event details including how many people are registered and how many
  spots are left.
- List and search participants of an event by name or email.
- Check a participant in at the event.
- Interactive API documentation (Swagger UI) generated automatically.

## Tech Stack

| Layer          | Technology                     |
|----------------|---------------------------------|
| Language       | Python 3.12                     |
| Web framework  | FastAPI                         |
| ORM            | SQLAlchemy 2.0                  |
| Database       | SQLite (file-based, no server needed) |
| Validation     | Pydantic v2                     |
| Testing        | Pytest + FastAPI TestClient     |
| Containerization | Docker / Docker Compose       |

SQLite was chosen because the project scope is small (a single club's events)
and it requires no separate database server, which keeps setup and deployment
simple. The `DATABASE_URL` environment variable can be swapped to point at
PostgreSQL or another SQLAlchemy-supported database without changing
application code.

## Project Structure

```
event-api/
├── app/
│   ├── main.py        # FastAPI app and route definitions
│   ├── models.py       # SQLAlchemy ORM models (Event, Participant)
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── crud.py           # Business logic (capacity checks, search, etc.)
│   └── database.py        # DB engine/session setup
├── tests/
│   └── test_events.py    # Pytest test suite (13 tests)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Running Locally (without Docker)

Requirements: Python 3.12+

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the API
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.
Interactive docs (Swagger UI): `http://localhost:8000/docs`

A SQLite file `events.db` is created automatically in the project folder on
first run.

## Running with Docker

Requirements: Docker and Docker Compose.

```bash
docker compose up --build
```

The API will be available at `http://localhost:8000`, with the database file
persisted in a Docker volume (`db_data`) so data survives container restarts.

To stop:

```bash
docker compose down
```

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

The test suite uses an isolated in-memory SQLite database, so running tests
never touches your local `events.db` file. It covers:

- health check;
- event creation, retrieval, listing, and validation (e.g. capacity must be > 0);
- successful registration;
- registration against a non-existent event (404);
- duplicate email registration (409);
- registration beyond capacity (409);
- `spots_left` calculation after registration;
- participant listing and search by name/email;
- successful check-in;
- check-in of a non-existent participant (404).

All 13 tests currently pass.

## API Reference

| Method | Endpoint                                   | Description                          |
|--------|---------------------------------------------|---------------------------------------|
| GET    | `/health`                                   | Health check                          |
| POST   | `/events`                                   | Create an event                       |
| GET    | `/events`                                   | List all events                       |
| GET    | `/events/{event_id}`                        | Get event details + spots left        |
| POST   | `/events/{event_id}/register`               | Register a participant                |
| GET    | `/events/{event_id}/participants?search=`   | List/search participants of an event  |
| POST   | `/events/{event_id}/checkin/{participant_id}` | Check in a participant              |

Full request/response schemas are available at `/docs` once the server is running.

### Example: create an event

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
        "title": "Python Workshop",
        "description": "Intro to FastAPI",
        "date": "2026-08-15T18:00:00",
        "capacity": 30
      }'
```

### Example: register a participant

```bash
curl -X POST http://localhost:8000/events/1/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice Smith", "email": "alice@example.com"}'
```

## Limitations / Possible Improvements

- No authentication/authorization — any client can create events or check
  people in. In a production version, organizer actions would require login.
- No email confirmation sent to participants after registration.
- No pagination on `/events` or `/participants` listings, which would matter
  once the number of events/participants grows large.
- SQLite is not ideal for concurrent write-heavy production workloads;
  PostgreSQL would be a straightforward upgrade using the existing
  `DATABASE_URL` configuration point.
