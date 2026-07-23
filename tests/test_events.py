from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# ---------- Isolated test database (in-memory SQLite, fresh per test) ----------
# StaticPool keeps a single connection alive so every session in a test
# sees the same in-memory database instead of each getting a fresh one.

TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture()
def client():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def make_event(client, capacity=2):
    payload = {
        "title": "Python Workshop",
        "description": "Intro to FastAPI",
        "date": (datetime.now() + timedelta(days=7)).isoformat(),
        "capacity": capacity,
    }
    resp = client.post("/events", json=payload)
    assert resp.status_code == 201
    return resp.json()


# ---------- Health ----------

def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# ---------- Events ----------

def test_create_and_get_event(client):
    event = make_event(client, capacity=5)
    resp = client.get(f"/events/{event['id']}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Python Workshop"
    assert data["registered_count"] == 0
    assert data["spots_left"] == 5


def test_get_nonexistent_event_returns_404(client):
    resp = client.get("/events/999")
    assert resp.status_code == 404


def test_list_events_empty_then_populated(client):
    resp = client.get("/events")
    assert resp.status_code == 200
    assert resp.json() == []

    make_event(client)
    resp = client.get("/events")
    assert len(resp.json()) == 1


def test_create_event_invalid_capacity_rejected(client):
    payload = {
        "title": "Bad Event",
        "date": datetime.now().isoformat(),
        "capacity": 0,  # must be > 0
    }
    resp = client.post("/events", json=payload)
    assert resp.status_code == 422


# ---------- Registration ----------

def test_register_participant_success(client):
    event = make_event(client, capacity=2)
    resp = client.post(
        f"/events/{event['id']}/register",
        json={"name": "Alice", "email": "alice@example.com"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Alice"
    assert data["checked_in"] is False


def test_register_for_nonexistent_event_returns_404(client):
    resp = client.post(
        "/events/999/register", json={"name": "Bob", "email": "bob@example.com"}
    )
    assert resp.status_code == 404


def test_register_duplicate_email_rejected(client):
    event = make_event(client, capacity=5)
    client.post(
        f"/events/{event['id']}/register",
        json={"name": "Alice", "email": "alice@example.com"},
    )
    resp = client.post(
        f"/events/{event['id']}/register",
        json={"name": "Alice Again", "email": "alice@example.com"},
    )
    assert resp.status_code == 409


def test_register_beyond_capacity_rejected(client):
    event = make_event(client, capacity=1)
    ok = client.post(
        f"/events/{event['id']}/register",
        json={"name": "Alice", "email": "alice@example.com"},
    )
    assert ok.status_code == 201

    full = client.post(
        f"/events/{event['id']}/register",
        json={"name": "Bob", "email": "bob@example.com"},
    )
    assert full.status_code == 409
    assert "capacity" in full.json()["detail"].lower()


def test_spots_left_decreases_after_registration(client):
    event = make_event(client, capacity=3)
    client.post(
        f"/events/{event['id']}/register",
        json={"name": "Alice", "email": "alice@example.com"},
    )
    resp = client.get(f"/events/{event['id']}")
    assert resp.json()["spots_left"] == 2


# ---------- Participant listing / search ----------

def test_list_participants_and_search(client):
    event = make_event(client, capacity=5)
    client.post(
        f"/events/{event['id']}/register",
        json={"name": "Alice Smith", "email": "alice@example.com"},
    )
    client.post(
        f"/events/{event['id']}/register",
        json={"name": "Bob Jones", "email": "bob@example.com"},
    )

    all_resp = client.get(f"/events/{event['id']}/participants")
    assert len(all_resp.json()) == 2

    search_resp = client.get(f"/events/{event['id']}/participants?search=alice")
    results = search_resp.json()
    assert len(results) == 1
    assert results[0]["name"] == "Alice Smith"


# ---------- Check-in ----------

def test_checkin_marks_participant_checked_in(client):
    event = make_event(client, capacity=5)
    reg = client.post(
        f"/events/{event['id']}/register",
        json={"name": "Alice", "email": "alice@example.com"},
    ).json()

    resp = client.post(f"/events/{event['id']}/checkin/{reg['id']}")
    assert resp.status_code == 200
    assert resp.json()["checked_in"] is True


def test_checkin_nonexistent_participant_returns_404(client):
    event = make_event(client, capacity=5)
    resp = client.post(f"/events/{event['id']}/checkin/999")
    assert resp.status_code == 404
