# AGENTS.md — PSEB AI Training Bootcamp Repository Guidelines

This file defines the working rules, project conventions, engineering principles, and Git standards for all assignments and projects in this repository (`d:\Training\bootcamp`).

---

## 1. Starting a New Assignment / Project

1. **Analyze First:** Read the assignment brief, starter code, and tests thoroughly before writing any code. Summarize the requirements and confirm scope with the user if anything is ambiguous.
2. **Standalone Project Folder:** Create a dedicated kebab-case folder at the repository root (e.g., `mini-ticket-tracker/`, `karachi-housing-finder/`). Every project must be self-contained so anyone can set up, run, and test it directly from inside that folder.
3. **Required Project Files:**
   - Isolated virtual environment: `.venv/` inside the project folder (never committed).
   - `requirements.txt`: exact dependencies required for that project.
   - `pytest.ini`: configure `addopts = --basetemp=.pytest_tmp` so `pytest -v` works reliably on Windows without hitting `AppData\Local\Temp` permission errors.
   - `.env.example` (when environment variables are used): never commit `.env`.
   - `README.md`: project overview, setup/install steps, how to run the app, and how to run `pytest`.
4. **Root Documentation:** Add the new project to the root `README.md` (`bootcamp/README.md`).

---

## 2. Scope & Engineering Principles

- **Strict Scope Discipline:** Implement **only** the required tasks. Do **not** implement stretch goals or extra features unless the user explicitly asks for them.
- **YAGNI (You Aren't Gonna Need It):** Keep solutions minimal, direct, and readable. Avoid speculative abstractions, unused helpers, or unnecessary dependencies.
- **DRY (Don't Repeat Yourself):** Reuse shared constants, schemas, and helper functions (e.g., a single SQLite connection helper, shared column lists, or transition maps) instead of duplicating logic across functions or files.
- **Clean Finished Code:** Remove starter-repo `TODO` comments, placeholder hints, and "starter repo" text once the corresponding tasks are implemented.
- **Protect Raw Data:** Keep `data/raw/` untouched. Write cleaned outputs/databases to `data/cleaned/` (or the target output directory) using repeatable/idempotent operations.
- **Safe Queries & Isolated Tests:** Always use parameterized SQL (`?` placeholders — never f-strings) and pytest's `tmp_path` fixture so tests never touch local databases.

---

## 3. Git Workflow & Commit History

- **Single Repo Root:** `bootcamp/` is the only `.git` repository root. Do **not** initialize nested `.git` directories inside individual assignment folders.
- **Commit by Commit:** Make small, logical commits — one cohesive unit of work per commit (e.g., initialize starter files -> Task 1 ETL -> Task 2 SQL queries -> Task 3 matcher -> Task 4 UI/charts -> README/docs).
- **Clear Commit Messages:** Use concise, imperative commit messages describing *what* was done (e.g., `Implement repeatable ETL pipeline in housing_service.py`).
- **Keep Ignored Files Out of Git:** Never commit `.venv/`, `.env`, `*.db`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.pytest_tmp/`, or generated data artifacts. Verify with `git status` before finishing.

---

## 4. Verification Before Finishing

- Run `pytest -v` inside the project's `.venv` and confirm all tests pass.
- Run `python -m py_compile` on modified Python files to verify there are no syntax issues.
- Confirm the app (FastAPI / Streamlit / CLI) imports and runs cleanly.
- Confirm `git status` shows a clean working tree with no untracked temporary files.
