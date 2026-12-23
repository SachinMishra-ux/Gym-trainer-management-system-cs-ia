# Gym Trainer Management System (IB CS IA)

A full-stack management web application built for personal trainers to manage clients, session schedules, cancellation/compensation workflows, and payment tracking.

## 🏗 Architecture Overview

- **Frontend:** Streamlit (UI with multi-page navigation)
- **Backend:** FastAPI (RESTful API, Pydantic validation, business rules)
- **Database:** SQLite (`gym_trainer.db`)
- **Data Access:** SQLAlchemy ORM / DDL SQL scripts

---

## 📁 Project Structure

```text
Gym-trainer-management-system-cs-ia/
├── frontend/
│   ├── app.py                 # Streamlit Client Directory, Registration, Profile & Session History page
│   ├── api_client.py          # API wrapper client for FastAPI endpoints
│   └── pages/
│       ├── dashboard.py       # Trainer dashboard & metrics
│       ├── clients.py         # Client management & profiles
│       ├── schedule.py        # Daily schedule & gym grouping
│       └── payments.py        # Payment status tracking
├── backend/
│   ├── main.py                # FastAPI app entry point (/health & CORS)
│   ├── database.py            # Database connection & SQLAlchemy setup
│   ├── api/
│   │   ├── clients.py         # Implemented: GET /clients, GET /clients/{id}, GET /clients/{id}/sessions, POST /clients
│   │   ├── sessions.py        # Implemented: POST /sessions, PATCH /sessions/{id}/complete
│   │   ├── payments.py        # Payments router
│   │   └── dashboard.py       # Dashboard router
│   ├── schemas/
│   │   ├── client.py          # Client Pydantic schemas (ClientCreate, ClientResponse)
│   │   └── session.py         # Session Pydantic schemas (SessionBase, SessionCreate, SessionCompleteRequest, SessionResponse)
│   ├── models/
│   │   ├── client.py          # Client SQLAlchemy model
│   │   └── session.py         # Session SQLAlchemy model
│   ├── services/              # Business logic layer
│   └── repositories/          # Data access layer
├── database/
│   ├── schema.sql             # SQLite DDL creation script (Clients, Sessions, Payments)
│   ├── seed.sql               # Seed SQL script (20 clients, 77 sessions, 40 payments)
│   └── schema.md              # Database documentation & Mermaid ERD diagram
├── docs/
│   └── CLIENT_MANAGEMENT_MODULE.md # Technical documentation & flow report
├── tests/                     # Automated test suites
├── data/
│   └── seed.py                # Python seed script
├── requirements.txt
├── README.md
└── .env.example
```

---

## 🔌 Implemented APIs

| Method   | Endpoint                          | Description                                                                             |
| -------- | --------------------------------- | --------------------------------------------------------------------------------------- |
| `GET`  | `/health`                       | Health check endpoint returning backend status                                          |
| `GET`  | `/clients`                      | List all clients (supports `?active_only=true`)                                       |
| `GET`  | `/clients/{client_id}`          | Retrieve details for a specific client by ID (returns 404 if not found)                 |
| `GET`  | `/clients/{client_id}/sessions` | Retrieve complete chronological session history for a client (returns 404 if not found) |
| `POST` | `/clients`                      | Create a new client record                                                              |
| `POST` | `/sessions`                     | Create a workout session (validates client, date/time, and prevents double-booking)     |
| `PATCH` | `/sessions/{session_id}/complete` | Mark a scheduled or compensation session as completed (404 if missing, 400 if invalid)  |

---

## 🚀 How to Run

### 1. Initialize Database & Seed Records

```bash
sqlite3 gym_trainer.db < database/schema.sql
sqlite3 gym_trainer.db < database/seed.sql
```

### 2. Start Backend API Server

```bash
uvicorn backend.main:app --reload --port 8000
```

- Swagger API Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 3. Start Streamlit UI Page

```bash
streamlit run frontend/app.py
```

- Web UI: [http://localhost:8501](http://localhost:8501)
