# Mini Task/Ticket Tracker

A full-stack Mini Task/Ticket Tracker built with **FastAPI**, **SQLite**, **Pydantic**, **Streamlit**, and **pytest**.

## Features

- **FastAPI + SQLite API** (`app/main.py`, `app/db.py`)
  - `GET /health` — returns `{"status": "ok"}`
  - `POST /tickets` — validates input and creates a ticket in SQLite (HTTP `201`)
  - `GET /tickets` — lists all saved tickets newest-first
  - `PATCH /tickets/{ticket_id}` — updates `status` and/or `priority` using parameterized SQL, enforcing forward status transitions (`open` -> `in_progress`/`done`, `in_progress` -> `done`, `done` is final) and returning HTTP `404` if the ticket does not exist
- **Pydantic Validation** (`app/schemas.py`)
  - Rejects empty/blank `title` values, invalid `priority` (`low`, `medium`, `high`) or `status` (`open`, `in_progress`, `done`) values, and disallowed backward status transitions with HTTP `422`
- **Streamlit UI** (`ui/streamlit_app.py`)
  - Create new tickets, view all tickets, and advance any ticket's status along the valid lifecycle (`open` -> `in_progress`/`done`, `in_progress` -> `done`) directly against the FastAPI backend
- **Automated Tests** (`tests/test_tickets.py`)
  - 10 `pytest` tests isolated with `tmp_path` so tests never touch your local `tickets.db`

## Project Structure

```text
mini-ticket-tracker/
├── app/
│   ├── __init__.py
│   ├── db.py           # SQLite persistence layer (parameterized queries)
│   ├── main.py         # FastAPI application and routes
│   └── schemas.py      # Pydantic request/response models
├── ui/
│   └── streamlit_app.py  # Streamlit frontend
├── tests/
│   └── test_tickets.py   # pytest test suite
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Setup & Installation

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # PowerShell:
   .venv\Scripts\Activate.ps1
   # Windows Git Bash:
   source .venv/Scripts/activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create your local `.env` file from the example template (`.env` and `*.db` are git-ignored):
   ```bash
   cp .env.example .env
   ```

## Run the API and UI

Open **two terminals** with `.venv` activated in both:

1. **Terminal 1 — FastAPI backend:**
   ```bash
   uvicorn app.main:app --reload
   ```
   - API base URL: `http://127.0.0.1:8000`
   - Interactive Swagger docs: `http://127.0.0.1:8000/docs`

2. **Terminal 2 — Streamlit UI:**
   ```bash
   streamlit run ui/streamlit_app.py
   ```
   - Browser UI: `http://localhost:8501`

## Run Tests

```bash
pytest -v
```

All 10 tests run against temporary SQLite databases created via pytest's `tmp_path` fixture and verify health checks, ticket creation/listing, partial `PATCH` updates, ticket status lifecycle transitions, Pydantic `422` validation, and `404` handling.
