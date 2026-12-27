# A Project Work Report on "TUITION CLASS ENROLLMENT MANAGER (EDUVANCE)"

**Course:** Skill Lab – AI Assisted Software Development (1BCSK307)  
**Degree:** Bachelor of Engineering in Computer Science and Engineering  
**Institution:** BMS Institute of Technology & Management (Autonomous Institution Under VTU), Yelahanka, Bengaluru – 560119  
**Academic Year:** 2026–2027  
**Submitted By:** Shreyas A G  
**Database:** `tuition.db`  

---

## Chapter 1: Introduction

### 1.1 Introduction to the Project
Educational coaching centres and tuition institutes frequently rely on manual registers or disconnected spreadsheets to track student admissions, batch capacities, and fee payments. Manual record-keeping introduces transcription errors, double-booking of seats, delayed fee reconciliation, and lost student histories. **EDUVANCE — Tuition Class Enrollment Manager** is a full-stack digital management platform designed to streamline student enrollment, batch seat allocation, fee collection tracking, and analytical reporting through a modern web interface backed by a RESTful API and relational database.

### 1.2 Problem Statement
An organisation maintains each enrollment manually, which causes errors, delays, and lost records. The objective of this project is to build a **Tuition Class Enrollment Manager** using an AI-assisted software engineering workflow with Python, Streamlit, FastAPI, SQLite (`tuition.db`), a Python virtual environment, and Git/GitHub.

### 1.3 Motivation and Objectives
The primary motivation is to eliminate manual administrative overhead while enforcing strict data integrity at the backend layer. Key objectives include:
- Centralizing student enrollment, batch management, and fee payment records in a relational SQLite database (`tuition.db`).
- Decoupling the user interface from database operations by routing all persistence through a FastAPI REST API.
- Enforcing business rules atomically on the server, specifically ensuring that no batch ever exceeds its configured seat limit.
- Providing an intuitive, responsive SaaS-style administrative dashboard with real-time KPIs, charts, and CSV exports.

### 1.4 Scope of the Project
The system covers authentication for the administrator, CRUD operations for student enrollments, batch capacity management, partial and full fee payment tracking, date-filtered analytical reports, and downloadable CSV exports.

---

## Chapter 2: Requirement Analysis

### 2.1 Functional Requirements
1. **Add New Enrollment:** Capture Student Name, Phone, Email, Subject, Batch, Fee, Enrollment Date, Status, and Remarks.
2. **View All Records:** Display all enrollments in a structured, sortable table with a dedicated Student Details view.
3. **Edit and Delete Records:** Allow updating student details, switching batches, and deleting records with modal confirmation dialogs.
4. **Search and Filter:** Search across key fields (name, phone, email, subject) and filter by subject, batch, status, and enrollment date range.
5. **Status Tracking:** Track enrollment lifecycle across `Enrolled`, `Completed`, and `Dropped`, releasing seats automatically when a student completes or drops out.
6. **Summary Dashboard:** Display live record counts by status, fee collection metrics, available seats, and interactive visualizations.
7. **Batch & Fee Management:** Create/update/delete batches with seat limits, record partial/full fee payments, and compute remaining balances.
8. **Reporting & Export:** Generate batch occupancy, subject-wise, status-wise, and fee balance reports with CSV export support.

### 2.2 Non-Functional Requirements
- **Modularity:** Clear separation between `backend/` (FastAPI + SQLite) and `frontend/` (Streamlit HTTP client + UI views).
- **Data Integrity & Concurrency:** Foreign key enforcement (`PRAGMA foreign_keys = ON`) and atomic `BEGIN IMMEDIATE` transactions.
- **Usability & Accessibility:** Consistent typography, clear validation errors, toast notifications, and keyboard focus indicators.

### 2.3 Technology Requirements
- **Language:** Python 3.14
- **Frontend:** Streamlit (`1.69.0`), Plotly (`7.3.0`), Pandas, Requests
- **Backend:** FastAPI (`0.168.4`), Uvicorn (`0.58.0`), Pydantic v2 (`2.14.4`), `email-validator`
- **Database:** SQLite (`tuition.db`)
- **Testing & Version Control:** Pytest (`9.2.0`), HTTPX (`0.29.0`), Git & GitHub

---

## Chapter 3: AI-Assisted Development Approach

### 3.1 AI Tools Used
The project was developed iteratively using AI-assisted software engineering tools (Antigravity / LLM coding assistant) following a staged, prompt-driven workflow: workspace setup, database design, REST API implementation, UI/UX design, reporting/export features, and automated auditing.

### 3.2 Purpose of Using AI
AI assistance accelerated boilerplate generation, Pydantic schema design, SQLite constraint authoring, Plotly chart configuration, CSS styling, and comprehensive Pytest test-case generation while allowing rapid iteration on user-facing usability.

### 3.3 Prompts Used and Evaluation
Each development phase was driven by structured prompts specifying mandatory technologies, architectural boundaries (Streamlit communicating exclusively via FastAPI HTTP requests), business rules (atomic seat-limit validation), and verification criteria. Every AI-generated module was evaluated by running `compileall`, Pytest suites, and live browser walkthroughs, and refined whenever layout or logic issues were observed.

---

## Chapter 4: System Design and Architecture

### 4.1 System Architecture
EDUVANCE follows a strict three-tier client–server architecture:
1. **Presentation Tier (`frontend/`):** Streamlit web application rendering the login gate, sidebar navigation, dashboard charts, forms, and reports. It contains zero `sqlite3` imports and communicates exclusively via `TuitionAPIClient` over HTTP.
2. **Application Tier (`backend/`):** FastAPI REST API organized into `main.py`, `database.py`, `models.py`, `schemas.py`, `crud.py`, and modular routers (`batches.py`, `enrollments.py`, `payments.py`, `dashboard.py`).
3. **Data Tier (`tuition.db`):** SQLite relational database initialized automatically on FastAPI startup via lifespan hooks.

### 4.2 Database Schema
1. **`batches`**: `id` (PK), `batch_name` (UNIQUE), `subject`, `seat_limit` (`CHECK (seat_limit > 0)`), `start_time`.
2. **`enrollments`**: `id` (PK), `student_name`, `phone`, `email`, `subject`, `batch_id` (FK → `batches.id` `ON DELETE RESTRICT`), `fee` (`CHECK (fee >= 0)`), `enrollment_date`, `status` (`CHECK (status IN ('Enrolled', 'Completed', 'Dropped'))`), `remarks`.
3. **`fee_payments`**: `id` (PK), `enrollment_id` (FK → `enrollments.id` `ON DELETE CASCADE`), `amount` (`CHECK (amount > 0)`), `payment_date`, `payment_status` (`CHECK (payment_status IN ('Paid', 'Pending', 'Partial', 'Refunded'))`).

### 4.3 Application Workflow
Administrator signs in via the EDUVANCE login screen → Streamlit sends HTTP requests to `http://127.0.0.1:8000` → FastAPI validates payloads using Pydantic v2 → CRUD layer executes parameterized SQLite queries inside managed transactions → JSON or CSV responses return to Streamlit for rendering.

---

## Chapter 5: Implementation

### 5.1 Database & Backend Implementation
`backend/database.py` manages connections with `sqlite3.Row`, `PRAGMA foreign_keys = ON`, and `PRAGMA busy_timeout = 10000`, seeding demonstration records idempotently on startup. `backend/schemas.py` enforces non-empty strings, valid ISO dates, email format, phone digit rules (`7–15` digits), non-negative fees, and positive seat limits. `backend/crud.py` implements all CRUD operations and enforces the batch seat-limit rule using `BEGIN IMMEDIATE` transactions, excluding the current `enrollment_id` on updates to prevent double-counting.

### 5.2 REST API Endpoints
- `GET /`, `GET /health`, `GET /docs` (Swagger UI)
- `GET/POST /batches`, `GET/PUT/DELETE /batches/{batch_id}`
- `GET/POST /enrollments`, `GET /enrollments/export/csv`, `GET/PUT/DELETE /enrollments/{enrollment_id}`, `PATCH /enrollments/{enrollment_id}/status`
- `GET/POST /payments`, `GET/PUT/DELETE /payments/{payment_id}`
- `GET /dashboard/stats`, `GET /reports`

### 5.3 Frontend Implementation
`frontend/app.py` provides an authentication gate (`frontend/views/login.py`), navy pill-button sidebar navigation, topbar with quick search and capacity alert indicator, and toast notifications. Modular views in `frontend/views/` implement the interactive Plotly dashboard, student directory, student details profile, two-column enrollment form with live batch availability, batch cards, fee balance tracker, multi-tab reports with CSV exports, and settings.

---

## Chapter 6: AI-Assisted Coding and Debugging

During development, AI-assisted debugging identified and resolved several real issues:
1. **SQL Subquery Error in `get_reports`:** The initial `subject_rows` query referenced `e.id` on a `DISTINCT subject` subquery and joined `enrollments` redundantly. It was simplified to a direct `GROUP BY subject` aggregation.
2. **Sandbox Network Restriction During `pip install`:** Installing packages inside the network-isolated sandbox failed with `getaddrinfo failed` and was resolved by running `pip install` outside the sandbox.
3. **Streamlit `StreamlitWidgetAlreadyInstantiatedError`:** Modifying `st.session_state["nav_page"]` after instantiating a navigation widget caused a runtime crash on quick-search and back-navigation buttons. Resolved by introducing `pending_nav_page` state and replacing `st.radio` with `st.button` sidebar pills.
4. **KPI Card Raw HTML Rendering & Chart Y-Axis Ticks:** Leading indentation in multi-line HTML strings caused Markdown to render inner `<div>` tags as code blocks, and fractional Plotly ticks produced duplicate `0, 1, 1, 2` labels. Both were fixed using zero-indented HTML and `dtick=1` integer axis configuration.

---

## Chapter 7: Testing and Validation

### 7.1 Automated Test Suite
A total of **19 automated tests** across three test modules (`tests/test_database.py`, `tests/test_api.py`, `tests/test_audit.py`) were executed using `pytest`:
- **Database Tests (7 tests):** Verified schema creation, idempotent seeding, foreign-key enforcement, and `CHECK` constraints for negative fees, invalid seat limits, and invalid statuses.
- **API & Business Rule Tests (9 tests):** Verified Swagger `/docs`, full CRUD for batches/enrollments/payments, seat-limit enforcement (`HTTP 400`), seat release on `Completed`/`Dropped`, no double-counting on updates, multi-field search, sorting, date-filtered reports, and CSV exports.
- **Audit & Concurrency Tests (3 tests):** Verified 5-thread concurrent enrollment attempts against a 1-seat batch (exactly 1 `201`, 4 `400`), zero `sqlite3` references in `frontend/`, and `TuitionAPIClient` integration.

### 7.2 Live Browser Verification
All pages (`Login`, `Dashboard`, `Students`, `Student Details`, `Add Enrollment`, `Batches`, `Fee Management`, `Reports & Analytics`, `Settings`) were tested in a live browser at `1440×900` and `970×818` with zero Streamlit exceptions.

---

## Chapter 8: Results and Demonstration

Running Uvicorn (`127.0.0.1:8000`) and Streamlit (`localhost:8501`) launches the complete EDUVANCE platform. Administrators sign in, monitor live KPIs and Plotly analytics, enroll students with real-time seat checks, manage batch capacities, record partial/full fee payments, and export filtered CSV reports.

![EDUVANCE Application Interface](screenshots/app_preview.png)

---

## Chapter 9: Challenges and Learning Outcomes

### 9.1 Challenges Faced
- Handling concurrent enrollment requests safely in SQLite without race conditions (`BEGIN IMMEDIATE` + `PRAGMA busy_timeout`).
- Adapting Streamlit's default widget styling (radio circles, narrow containers, rerun state management) to achieve a commercial SaaS layout.
- Managing virtual environment launcher paths when moving the project directory on Windows.

### 9.2 Learning Outcomes
Gained practical experience in designing RESTful APIs with FastAPI and Pydantic v2, enforcing relational integrity in SQLite, decoupling frontend HTTP clients from backend databases, and systematically verifying AI-generated code through automated tests and live browser inspection.

---

## Chapter 10: Conclusion and Future Enhancements

### 10.1 Conclusion
**EDUVANCE — Tuition Class Enrollment Manager** successfully digitizes tuition centre operations with a clean FastAPI + SQLite backend and a polished Streamlit frontend. All functional requirements, validation rules, and concurrency constraints are verified and passing.

### 10.2 Future Enhancements
- Role-based multi-user authentication backed by hashed credentials in SQLite.
- Automated WhatsApp/email fee reminders and PDF receipt generation.
- Attendance tracking per batch session.

---

## Chapter 11: References

1. FastAPI Documentation — https://fastapi.tiangolo.com/
2. Streamlit Documentation — https://docs.streamlit.io/
3. SQLite Documentation — https://www.sqlite.org/docs.html
4. Pydantic v2 Documentation — https://docs.pydantic.dev/
5. Plotly Python Graphing Library — https://plotly.com/python/

---

## Chapter 12: Appendices

- **Appendix A – Prompts & Error Log:** Maintained in `prompts/ai_prompts.md`.
- **Appendix B – Automated Test Command:** `.\venv\Scripts\python.exe -m pytest -v` (19 passed).
- **Appendix C – Run Commands:**
  - Backend: `.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000`
  - Frontend: `.\venv\Scripts\python.exe -m streamlit run frontend/app.py`
