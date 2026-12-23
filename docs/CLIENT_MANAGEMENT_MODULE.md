# Technical Documentation Report: Client Management Module

**Project:** Gym Trainer Management System (IB CS IA)  
**Module:** Client APIs & Streamlit Frontend UI Integration  
**Date:** December 23, 2026  

---

## 1. Executive Summary

This report documents the design, architecture, validation logic, and end-to-end data flow for the **Client Management Module**. This module connects a **Streamlit** multi-tab frontend interface with a **FastAPI** RESTful backend operating over an **SQLite** database (`gym_trainer.db`).

The module supports four core client business workflows:
1. **Fetching Client Roster (`GET /clients`)**: Displays all registered clients with optional active status filtering and real-time name searching.
2. **Registering a Client (`POST /clients`)**: Validates input data (strict 10-digit phone validation, email format checking, non-empty name validation) and persists new client records in SQLite.
3. **Inspecting Client Details (`GET /clients/{client_id}`)**: Fetches details for an individual client record by ID, raising HTTP 404 if the record is missing.
4. **Viewing Client Session History (`GET /clients/{client_id}/sessions`)**: Fetches a client's complete chronological session history (scheduled, completed, cancelled, and linked compensation sessions), raising HTTP 404 if the client does not exist.
5. **Scheduling a Workout Session (`POST /sessions`)**: Validates client existence (`404`), date/time formats (`422`), and prevents same-trainer double-booking on active slots (`409 Conflict`), persisting new sessions in SQLite.
6. **Completing a Workout Session (`PATCH /sessions/{session_id}/complete`)**: Transitions a `scheduled` or `compensation` session to `completed` (with optional completion notes), returning `404` if missing and `400` if already completed or cancelled.

---

## 2. End-to-End System Architecture & Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor Trainer as User (Trainer)
    participant UI as Streamlit UI (frontend/app.py)
    participant APIClient as HTTP Client (frontend/api_client.py)
    participant API as FastAPI App (backend/main.py)
    participant Router as Client Router (backend/api/clients.py)
    participant Schema as Pydantic Validator (backend/schemas/client.py)
    participant ORM as SQLAlchemy Model (backend/models/client.py)
    participant DB as SQLite DB (gym_trainer.db)

    Note over Trainer, DB: Flow 1: Registering a New Client (POST /clients)
    Trainer->>UI: Fills Add Client form & clicks "Add Client"
    UI->>UI: Client-side validation (phone regex & length, email format)
    UI->>APIClient: create_client(name, phone, email, active)
    APIClient->>API: HTTP POST /clients {json_payload}
    API->>Router: Route request to create_client endpoint
    Router->>Schema: Instantiate ClientCreate(payload)
    alt Validation Failed (Invalid phone / email / empty name)
        Schema-->>Router: Raise ValueError
        Router-->>APIClient: HTTP 422 Unprocessable Entity
        APIClient-->>UI: Raise clean ValueError
        UI-->>Trainer: Render Error Banner (below form)
    else Validation Passed
        Schema-->>Router: Validated Pydantic object
        Router->>ORM: Instantiate Client(name, phone, email, active)
        Router->>DB: db.add() & db.commit()
        DB-->>Router: Return inserted record with generated ID
        Router-->>APIClient: HTTP 201 Created {ClientResponse JSON}
        APIClient-->>UI: Return client dict
        UI-->>Trainer: Render Success Banner (below form) & update metrics
    end

    Note over Trainer, DB: Flow 2: Viewing Client Directory (GET /clients)
    Trainer->>UI: Opens Client Directory tab
    UI->>APIClient: get_clients(active_only=False)
    APIClient->>API: HTTP GET /clients?active_only=false
    API->>Router: Route request to list_clients endpoint
    Router->>DB: db.query(Client).order_by(Client.id.asc()).all()
    DB-->>Router: Return list of Client ORM instances
    Router->>Schema: Serialize using ClientResponse
    Router-->>APIClient: HTTP 200 OK [ClientResponse list]
    APIClient-->>UI: List of client dicts
    UI-->>Trainer: Render DataFrame Table & Update Metric Cards

    Note over Trainer, DB: Flow 3: Client Details Lookup (GET /clients/{client_id})
    Trainer->>UI: Selects Client or Enters ID & clicks "Fetch Client Details"
    UI->>APIClient: get_client(client_id)
    APIClient->>API: HTTP GET /clients/{client_id}
    API->>Router: Route request to get_client endpoint
    Router->>DB: db.query(Client).filter(Client.id == client_id).first()
    alt Client Not Found
        DB-->>Router: Return None
        Router-->>APIClient: HTTP 404 Not Found {"detail": "Client with ID #X not found."}
        APIClient-->>UI: Raise ValueError("Client with ID #X not found.")
        UI-->>Trainer: Render Error Banner
    else Client Found
        DB-->>Router: Return Client ORM Instance
        Router->>Schema: Serialize using ClientResponse
        Router-->>APIClient: HTTP 200 OK {ClientResponse JSON}
        APIClient-->>UI: Return client detail dict
        UI-->>Trainer: Render Profile Summary Card
    end

    Note over Trainer, DB: Flow 4: Client Session History (GET /clients/{client_id}/sessions)
    Trainer->>UI: Clicks "Fetch Client Profile & History"
    UI->>APIClient: get_client_sessions(client_id)
    APIClient->>API: HTTP GET /clients/{client_id}/sessions
    API->>Router: Route request to get_client_sessions endpoint
    Router->>DB: Verify Client exists & query Session ordered by date, start_time, id
    alt Client Not Found
        DB-->>Router: Return None
        Router-->>APIClient: HTTP 404 Not Found {"detail": "Client with ID #X not found."}
        APIClient-->>UI: Raise ValueError("Client with ID #X not found.")
        UI-->>Trainer: Render Error Banner
    else Client Found
        DB-->>Router: Return chronological list of Session ORM instances
        Router->>Schema: Serialize using SessionResponse
        Router-->>APIClient: HTTP 200 OK [SessionResponse list]
        APIClient-->>UI: Return list of session dicts
        UI-->>Trainer: Render Session Metrics & Chronological History Table
    end
```

---

## 3. Implemented File Matrix

| File Path | Component | Responsibility & Changes Implemented |
|-----------|-----------|---------------------------------------|
| `backend/database.py` | Database Engine | Configured SQLAlchemy SQLite engine, session factory (`SessionLocal`), and FastAPI `get_db()` yield dependency. |
| `backend/models/client.py` | ORM Model | Defined `Client` SQLAlchemy model mapped to `clients` table columns (`id`, `name`, `phone`, `email`, `active`, `created_at`, `updated_at`). |
| `backend/models/session.py` | ORM Model | Defined `Session` SQLAlchemy model mapped to `sessions` table columns (`id`, `client_id`, `date`, `start_time`, `gym_location`, `body_part`, `status`, `original_session_id`, `notes`, `created_at`, `updated_at`). |
| `backend/schemas/client.py` | Pydantic Schemas | Implemented `ClientBase`, `ClientCreate`, and `ClientResponse` Pydantic v2 schemas with strict field validators. |
| `backend/schemas/session.py` | Pydantic Schemas | Implemented `SessionBase`, `SessionCreate` (date/time/status validators), `SessionCompleteRequest`, and `SessionResponse` Pydantic v2 schemas. |
| `backend/api/clients.py` | API Router | Implemented `GET /clients` (with `?active_only` filtering), `GET /clients/{client_id}` (single client lookup / 404 handling), `GET /clients/{client_id}/sessions` (chronological session history / 404 handling), and `POST /clients` with `try...except db.rollback()` error safety. |
| `backend/api/sessions.py` | API Router | Implemented `POST /sessions` (client check `404`, conflict check `409`) and `PATCH /sessions/{session_id}/complete` (state transition check `400`/`404`) with `db.rollback()` transaction safety. |
| `backend/main.py` | FastAPI Application | Configured FastAPI app, CORS middleware, model registration, `/health` endpoint, and included `clients` and `sessions` routers. |
| `frontend/api_client.py` | HTTP Helper | Implemented `check_health()`, `get_clients()`, `get_client()`, `get_client_sessions()`, `create_client()`, `create_session()`, and `complete_session()` functions using `requests`. |
| `frontend/app.py` | Streamlit UI | Primary multi-tab UI page containing health status badge, client roster table, registration form, Client Profile & Session History with "Mark as Completed" action (Tab 3), and Schedule Session form (Tab 4). |
| `database/schema.sql` | SQL DDL Script | SQLite table definitions for `clients`, `sessions`, and `payments` tables with `created_at` and `updated_at` timestamps. |
| `database/seed.sql` | SQL Seed Script | Seed data containing 20 clients, 77 workout sessions (scheduled, completed, cancelled, compensation), and 40 payment records. |

---

## 4. Key Design Decisions & Validation Logic

### A. Single Client Lookup & 404 Error Handling
- **API Endpoint**: `GET /clients/{client_id}` queries SQLite by primary key. If no matching record is found, it returns `HTTP 404 Not Found` with detail `"Client with ID #{client_id} not found."`.
- **Frontend Integration**: Tab 3 ("Client Details (GET /clients/{client_id})") allows trainers to select from a dropdown of existing roster clients or enter an ID manually. It displays a formatted Profile Summary Card upon success or an inline error banner if 404 occurs.

### B. Pydantic Schema Separation (`ClientCreate` vs. `ClientResponse`)
- **`ClientCreate`**: Inherits from `ClientBase` and enforces `@field_validator` checks exclusively during **new record creation**:
  - **Name Validator**: Rejects empty strings or whitespace-only names.
  - **Phone Validator**: Uses regex `^\+?[0-9\s\-()]{7,15}$` to reject letters/alphabets. Strips country code prefixes (`+91`, `+1`, `+44`) and verifies that the core number is **exactly 10 digits**.
  - **Email Validator**: Uses regex `^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$` to verify standard email format.
- **`ClientResponse`**: Inherits from `ClientBase` without input creation validation rules, allowing existing database rows to serialize cleanly to JSON.

---

## 5. Summary of API Endpoints

```http
### 1. Health Check
GET /health
Response 200 OK:
{
  "status": "healthy",
  "service": "Gym Trainer API"
}

### 2. List Clients
GET /clients?active_only=false
Response 200 OK:
[
  {
    "id": 1,
    "name": "Alex Johnson",
    "phone": "5550101",
    "email": "alex.j@example.com",
    "active": true,
    "created_at": "2026-08-01T09:00:00",
    "updated_at": "2026-08-01T09:00:00"
  }
]

### 3. Get Single Client Details
GET /clients/1
Response 200 OK:
{
  "id": 1,
  "name": "Alex Johnson",
  "phone": "5550101",
  "email": "alex.j@example.com",
  "active": true,
  "created_at": "2026-08-01T09:00:00",
  "updated_at": "2026-08-01T09:00:00"
}

GET /clients/9999
Response 404 Not Found:
{
  "detail": "Client with ID #9999 not found."
}

### 4. Get Client Session History
GET /clients/1/sessions
Response 200 OK:
[
  {
    "id": 1,
    "client_id": 1,
    "date": "2026-08-01",
    "start_time": "08:30",
    "gym_location": "Metro Power Gym",
    "body_part": "Legs & Calves",
    "status": "completed",
    "original_session_id": null,
    "notes": "Great form, completed full set.",
    "created_at": "2026-08-01T08:00:00",
    "updated_at": "2026-08-01T08:00:00"
  }
]

GET /clients/9999/sessions
Response 404 Not Found:
{
  "detail": "Client with ID #9999 not found."
}

### 5. Create Client
POST /clients
Content-Type: application/json
{
  "name": "Nandani Mishra",
  "phone": "8928376353",
  "email": "nandani@gmail.com",
  "active": true
}

Response 201 Created:
{
  "id": 21,
  "name": "Nandani Mishra",
  "phone": "8928376353",
  "email": "nandani@gmail.com",
  "active": true,
  "created_at": "2026-09-19T18:40:00",
  "updated_at": "2026-09-19T18:40:00"
}

### 6. Create Workout Session
POST /sessions
Content-Type: application/json
{
  "client_id": 1,
  "date": "2026-12-25",
  "start_time": "09:00",
  "gym_location": "Metro Power Gym",
  "body_part": "Chest & Triceps",
  "status": "scheduled",
  "notes": "Focus on progressive overload"
}

Response 201 Created:
{
  "id": 78,
  "client_id": 1,
  "date": "2026-12-25",
  "start_time": "09:00",
  "gym_location": "Metro Power Gym",
  "body_part": "Chest & Triceps",
  "status": "scheduled",
  "original_session_id": null,
  "notes": "Focus on progressive overload",
  "created_at": "2026-12-22T00:35:00",
  "updated_at": "2026-12-22T00:35:00"
}

Response 409 Conflict (double-booking):
{
  "detail": "Scheduling conflict: Session #78 is already booked on 2026-12-25 at 09:00 (Metro Power Gym)."
}

### 7. Mark Session Completed
PATCH /sessions/78/complete
Content-Type: application/json
{
  "notes": "Finished all 4 sets cleanly."
}

Response 200 OK:
{
  "id": 78,
  "client_id": 1,
  "date": "2026-12-25",
  "start_time": "09:00",
  "gym_location": "Metro Power Gym",
  "body_part": "Chest & Triceps",
  "status": "completed",
  "original_session_id": null,
  "notes": "Finished all 4 sets cleanly.",
  "created_at": "2026-12-22T00:35:00",
  "updated_at": "2026-12-23T11:05:00"
}

Response 400 Bad Request (cancelled or already completed):
{
  "detail": "Cannot complete Session #13 because it is cancelled."
}
```
