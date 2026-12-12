"""Pytest suite for the Mini Ticket Tracker API.

Uses pytest's built-in `tmp_path` fixture so every test runs against its own
brand-new temporary SQLite file and never touches your real `tickets.db`.
"""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Add the project root to `sys.path` so `from app.main import create_app` works.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    """Create a TestClient backed by a fresh temporary SQLite file."""
    app = create_app(db_path=tmp_path / "test_tickets.db")
    return TestClient(app)


def test_health(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_list_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    create_resp = client.post(
        "/tickets",
        json={"title": "Fix login timeout", "description": "Investigate session expiry", "priority": "high"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == "Fix login timeout"
    assert created["status"] == "open"

    list_resp = client.get("/tickets")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]


def test_update_ticket_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Update me"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "done"})
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["status"] == "done"
    assert updated["priority"] == created["priority"]


def test_update_ticket_priority_preserves_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Change priority", "priority": "low"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"priority": "high"})
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["priority"] == "high"
    assert updated["status"] == "open"


def test_create_ticket_invalid_priority(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post("/tickets", json={"title": "Bad priority", "priority": "critical"})
    assert resp.status_code == 422


def test_create_ticket_empty_title(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    empty_resp = client.post("/tickets", json={"title": ""})
    assert empty_resp.status_code == 422

    blank_resp = client.post("/tickets", json={"title": "   "})
    assert blank_resp.status_code == 422


def test_update_ticket_invalid_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Validate status"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "archived"})
    assert resp.status_code == 422


def test_update_missing_ticket_returns_404(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.patch("/tickets/9999", json={"status": "done"})
    assert resp.status_code == 404


def test_valid_status_lifecycle_open_to_in_progress_to_done(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Lifecycle ticket"}).json()

    in_prog = client.patch(f"/tickets/{created['id']}", json={"status": "in_progress"})
    assert in_prog.status_code == 200
    assert in_prog.json()["status"] == "in_progress"

    done = client.patch(f"/tickets/{created['id']}", json={"status": "done"})
    assert done.status_code == 200
    assert done.json()["status"] == "done"


def test_invalid_backward_status_transitions_rejected(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "No rollback"}).json()
    ticket_id = created["id"]

    # Move open -> in_progress, then reject in_progress -> open
    assert client.patch(f"/tickets/{ticket_id}", json={"status": "in_progress"}).status_code == 200
    back_to_open = client.patch(f"/tickets/{ticket_id}", json={"status": "open"})
    assert back_to_open.status_code == 422

    # Move in_progress -> done, then reject done -> open and done -> in_progress
    assert client.patch(f"/tickets/{ticket_id}", json={"status": "done"}).status_code == 200
    assert client.patch(f"/tickets/{ticket_id}", json={"status": "open"}).status_code == 422
    assert client.patch(f"/tickets/{ticket_id}", json={"status": "in_progress"}).status_code == 422

    # Updating priority alone on a done ticket is still allowed
    prio_resp = client.patch(f"/tickets/{ticket_id}", json={"priority": "high"})
    assert prio_resp.status_code == 200
    assert prio_resp.json()["priority"] == "high"
    assert prio_resp.json()["status"] == "done"
