# AI Development Prompts & Error Log

## Development Prompts Used

1. **Project Setup & Environment:**
   > Build a professional project called "Tuition Class Enrollment Manager" using Python, Streamlit, FastAPI, SQLite, virtual environment, and Git/GitHub. First inspect the workspace, create the folder structure, create `venv`, install dependencies, and prepare `requirements.txt`, `.gitignore`, and `README.md`.

2. **SQLite Database Layer:**
   > Develop the SQLite database with three tables (`ENROLLMENTS`, `BATCHES`, `FEE_PAYMENTS`), proper primary and foreign keys, `PRAGMA foreign_keys = ON`, constraints preventing negative fees and invalid seat limits, sample seed data, `database.py`, and automatic creation on FastAPI startup. Test the database before proceeding.

3. **FastAPI REST API Backend:**
   > Develop the complete FastAPI REST API backend with modular files (`main.py`, `database.py`, `models.py`, `schemas.py`, `crud.py`) supporting enrollment CRUD, search, filtering, status updates, batch management, dashboard statistics, fee payments, reports, Swagger `/docs`, and atomic backend seat-limit enforcement (no double-counting on updates, seat release on `Completed`/`Dropped`). Test every endpoint.

4. **Streamlit SaaS Frontend & Navigation:**
   > Build a premium, modern SaaS-style Streamlit frontend (clean white/light-grey background, navy blue primary, sky blue accent, rounded cards, status badges) with 7 sidebar navigation items (`Dashboard`, `Student Enrollments`, `Add Enrollment`, `Batch Management`, `Fee Management`, `Reports & Analytics`, `Settings`), communicating strictly with FastAPI over HTTP.

5. **Interactive Plotly Dashboard:**
   > Develop a complete interactive dashboard with 6 KPI cards (Total Students, Currently Enrolled, Completed Students, Dropped Students, Total Fee Collected, Available Batch Seats), 4 Plotly charts (status pie, subject bar, monthly admissions line, batch occupancy stacked bar), recent activity, latest registrations, batch capacity warnings, and fee collection summary. Test all calculations against database records.

6. **Core Functionality & Validation Completion:**
   > Complete sorting, student details view, batch occupancy percentage, fee balance tracking, and strict validation (empty mandatory fields, negative fees, email/phone validation, duplicate prevention). Test each operation individually.

7. **Reporting, Exports & Student Details:**
   > Add CSV exports (all and filtered student records), subject-wise, batch-wise, student status, and fee collection reports, date-based filtering, dedicated Student Details page, delete confirmations, empty states, and cross-page navigation. Test exports and reports with sample data.

8. **Final Audit & GitHub Preparation:**
   > Perform a complete final audit of all 13 requirements including concurrent enrollment attempts, verify Streamlit never accesses SQLite directly, prepare Git commits, and write complete documentation (`README.md` and `prompts/ai_prompts.md`).

---

## Actual Errors Encountered & Fixes

1. **SQL Subquery Column Reference in `backend/crud.py` (`get_reports`):**
   - **Issue:** During implementation of `get_reports`, the initial `subject_rows` SQL query referenced `e.id` on a `SELECT DISTINCT subject` subquery and joined `enrollments en`, which would have caused an invalid column error / multiplied `SUM(fee)`.
   - **Fix:** Simplified `subject_rows` to a direct `SELECT subject, COUNT(*), COUNT(CASE WHEN status = 'Enrolled' ...), COALESCE(SUM(fee), 0.0) FROM enrollments GROUP BY subject`.

2. **Sandboxed `pip install` Network Resolution Failure:**
   - **Issue:** Running `pip install -r requirements.txt` and `pip install plotly>=5.24.0` inside the default network-isolated sandbox failed with `NewConnectionError: [Errno 11001] getaddrinfo failed`.
   - **Fix:** Re-ran the `pip install` commands outside the sandbox so packages downloaded from PyPI into `venv` cleanly.

3. **File Edit Target Mismatch in `backend/routers/enrollments.py`:**
   - **Issue:** An `edit_file` call adding `csv`, `io`, and `StreamingResponse` imports failed because the target snippet omitted a blank line between `import sqlite3` and `from typing import Literal`.
   - **Fix:** Read lines 1–15 of `backend/routers/enrollments.py` and reapplied the exact target replacement.
