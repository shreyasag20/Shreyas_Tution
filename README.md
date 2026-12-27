# Tuition Class Enrollment Manager

A full-stack Python web application for managing tuition classes, student enrollments, batch seat capacities, fee payments, and analytical reports. Built with a clean separation of concerns: **Streamlit** serves as the SaaS-style frontend, **FastAPI** powers the REST API and business logic, and **SQLite** provides relational persistence accessed exclusively through FastAPI.

---

## Features

- **Executive Interactive Dashboard (Plotly):**
  - 6 live KPI cards: Total Students, Currently Enrolled, Completed Students, Dropped Students, Total Fee Collected, Available Batch Seats.
  - 4 interactive Plotly charts: Enrollment Status Distribution (Pie), Subject-wise Enrollment (Bar), Monthly Admissions Trend (Line), and Batch Occupancy (Stacked Bar).
  - Batch capacity warnings (`Full` / `Near Capacity`), fee collection summary, recent fee activity, and latest student registrations.
- **Student Enrollment Management:**
  - Add, view, edit, and delete student enrollments (with confirmation).
  - Search by student name; filter by subject, batch, status, and enrollment date range; sort by ID, name, subject, fee, date, or status.
  - Dedicated **Student Details** page displaying profile info, batch assignment, fee balance, and payment history.
- **Batch Management & Seat-Limit Enforcement:**
  - Create, edit, and delete batches with maximum seat limits.
  - Real-time active enrollment count, available seats, and occupancy percentage.
  - Atomic backend enforcement (`HTTP 400`) preventing batches from exceeding `seat_limit`, releasing seats when students move to `Completed` or `Dropped`, and avoiding double-counting on updates.
- **Fee Management:**
  - Record full or partial payments, track `Paid`, `Partial`, `Pending`, and `Refunded` statuses.
  - Student fee balance summary (Total Fee, Amount Paid, Remaining Balance) and filterable payment history.
- **Reports & CSV Exports:**
  - Batch occupancy, subject-wise, student status, and fee collection reports with date filtering.
  - Download all or filtered student records as CSV directly from FastAPI.

---

## Technology Stack

- **Language:** Python 3.14+
- **Frontend:** Streamlit, Plotly, Pandas, Requests
- **Backend:** FastAPI, Uvicorn, Pydantic v2 (`email-validator`)
- **Database:** SQLite (`sqlite3` with `PRAGMA foreign_keys = ON`)
- **Testing:** Pytest, HTTPX (`fastapi.testclient`)
- **Version Control:** Git & GitHub

---

## Project Folder Structure

```text
TUTION_MANAGER/
├── backend/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app, lifespan DB init, exception handlers
│   ├── database.py              # SQLite connection, schema creation, sample seeding
│   ├── models.py                # Domain constants & dataclasses
│   ├── schemas.py               # Pydantic v2 validation & response models
│   ├── crud.py                  # Database CRUD & atomic business rules
│   └── routers/
│       ├── __init__.py
│       ├── batches.py           # /batches endpoints
│       ├── enrollments.py       # /enrollments & /enrollments/export/csv endpoints
│       ├── payments.py          # /payments endpoints
│       └── dashboard.py         # /dashboard/stats & /reports endpoints
├── frontend/
│   ├── __init__.py
│   ├── app.py                   # Streamlit entry point, auth gate & navigation
│   ├── api_client.py            # HTTP client for FastAPI (no direct SQLite)
│   ├── theme.py                 # EDUVANCE SaaS design system & Lucide icons
│   └── views/
│       ├── __init__.py
│       ├── login.py             # Sign In & Create Account interface
│       ├── dashboard.py
│       ├── enrollments.py
│       ├── student_details.py
│       ├── add_enrollment.py
│       ├── batches.py
│       ├── fees.py
│       ├── reports.py
│       └── settings.py
├── docs/
│   ├── PROJECT_REPORT.md        # Complete 12-chapter project report
│   ├── EDUVANCE_Project_Report.rtf # Word-formatted report (14pt/12pt/1.5)
│   ├── generate_report_docx.py  # Script to export .docx report
│   └── screenshots/
│       └── app_preview.png      # Verified UI screenshot
├── prompts/
│   └── ai_prompts.md            # Development prompts & error-fix log
├── tests/
│   ├── __init__.py
│   ├── test_database.py
│   ├── test_api.py
│   └── test_audit.py
├── tuition.db                   # SQLite database (auto-created on startup)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Installation Instructions

1. **Clone the repository:**
   ```powershell
   git clone <your-github-repo-url>
   cd TUTION_MANAGER
   ```

2. **Set up the Python virtual environment** (see below) and install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

---

## Virtual Environment Setup

Create and activate `venv` on Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

---

## How to Run FastAPI

Start the FastAPI backend server (automatically creates and seeds `tuition.db` on startup):

```powershell
.\venv\Scripts\uvicorn.exe backend.main:app --reload --host 127.0.0.1 --port 8000
```

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **Health Check:** `http://127.0.0.1:8000/health`

---

## How to Run Streamlit

In a second terminal (with FastAPI running), launch the Streamlit frontend:

```powershell
.\venv\Scripts\streamlit.exe run frontend/app.py
```

By default, Streamlit connects to `http://127.0.0.1:8000` (configurable via the `TUITION_API_URL` environment variable or the **Settings** page in the UI).

---

## Database Information

- **Engine:** SQLite (`tuition.db`, overridable via `TUITION_DB_PATH`).
- **Foreign Keys:** Enforced on every connection via `PRAGMA foreign_keys = ON;`, with `PRAGMA busy_timeout = 10000;` and `BEGIN IMMEDIATE` transactions for atomic seat-limit checks.
- **Tables:**
  1. `batches` (`id`, `batch_name` UNIQUE, `subject`, `seat_limit > 0`, `start_time`)
  2. `enrollments` (`id`, `student_name`, `phone`, `email`, `subject`, `batch_id` FK → `batches.id`, `fee >= 0`, `enrollment_date`, `status` IN `('Enrolled', 'Completed', 'Dropped')`, `remarks`)
  3. `fee_payments` (`id`, `enrollment_id` FK → `enrollments.id`, `amount > 0`, `payment_date`, `payment_status` IN `('Paid', 'Pending', 'Partial', 'Refunded')`)

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health check |
| `GET` | `/batches` | List all batches with occupancy & available seats |
| `GET` | `/batches/{batch_id}` | Get batch by ID |
| `POST` | `/batches` | Create a new batch |
| `PUT` | `/batches/{batch_id}` | Update batch details & seat limit |
| `DELETE` | `/batches/{batch_id}` | Delete an empty batch |
| `GET` | `/enrollments` | List, search, filter (subject, batch, status, date), and sort enrollments |
| `GET` | `/enrollments/export/csv` | Export all or filtered enrollments to CSV |
| `GET` | `/enrollments/{enrollment_id}` | Get enrollment by ID |
| `POST` | `/enrollments` | Create enrollment (enforces seat limit & duplicate check) |
| `PUT` | `/enrollments/{enrollment_id}` | Update enrollment (no double-counting on seat limit) |
| `PATCH` | `/enrollments/{enrollment_id}/status` | Update status (`Enrolled`, `Completed`, `Dropped`) |
| `DELETE` | `/enrollments/{enrollment_id}` | Delete enrollment and cascade payments |
| `GET` | `/payments` | List fee payments (filter by `enrollment_id`, `payment_status`) |
| `GET` | `/payments/{payment_id}` | Get payment by ID |
| `POST` | `/payments` | Record a fee payment |
| `PUT` | `/payments/{payment_id}` | Update a fee payment |
| `DELETE` | `/payments/{payment_id}` | Delete a fee payment |
| `GET` | `/dashboard/stats` | Dashboard KPIs, chart datasets, warnings, and recent activity |
| `GET` | `/reports` | Batch, subject, status, and fee balance reports (supports date filtering) |

---

## Screenshots

![Tuition Class Enrollment Manager UI](docs/screenshots/app_preview.png)

- **Executive Dashboard:** KPI cards, Plotly charts, capacity alerts, and fee summary.
- **Student Enrollments & Details:** Searchable/filterable table, CSV export, and Student Details profile page.
- **Reports & Analytics:** Multi-tab analytical reports with date-range filtering and CSV downloads.

---

## Testing Instructions

Run the full automated test suite (database constraints, FastAPI endpoints, concurrency, reports, CSV exports, and frontend-API isolation):

```powershell
.\venv\Scripts\python.exe -m pytest -v
```
