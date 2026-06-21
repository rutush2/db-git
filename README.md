# DB-Git

A Git-inspired schema version control engine and live monitoring dashboard for SQLite databases. This system tracks database structural changes, maintains a migration snapshot timeline, and offers an interactive playground to safely modify and commit schemas in real time.

---

## System Architecture

The project contains a Python FastAPI backend architecture handling the relational inspection engine and a decoupled frontend user interface layer.

```
db-git/
├── backend/
│   ├── .dbgit/                 # Core tracking system metadata
│   ├── app/
│   │   ├── .dbgit/
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── routes.py       # API endpoints definitions
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── compiler.py     # DDL compiler execution script
│   │   │   ├── diff.py         # Algorithmic schema comparison engine
│   │   │   ├── inspector.py    # PRAGMA structure mining tools
│   │   │   └── vcs.py          # Version control snapshot logic
│   │   ├── schema_history/
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   ├── migration_loop.py
│   │   │   └── runner.py
│   │   ├── __init__.py         # Package initialization layer
│   │   ├── main.py             # Server initialization file
│   │   └── target_db.sqlite    # Operational workspace runtime database
│   ├── schema_history/
│   ├── venv/                   # Python virtual environment context
│   ├── init_target_db.py       # Direct seed database script
│   ├── requirements.txt        # System application dependencies index
│   ├── target_database.db
│   ├── target_db.sqlite
│   └── vcs_history.json
├── frontend/
│   ├── app.js                  # Asynchronous client sync routine engine
│   ├── index.html              # Dashboard control panel user interface
│   ├── target_database.db
│   ├── test_rollback.py
│   └── vcs_history.json
└── README.md                   # System project documentation blueprint

```

---

## Key Features

* **Live Schema Inspection:** Dynamic structural parsing of SQLite destination target databases using native database drivers.
* **Timeline Tracking:** Snapshot history logging with automated cryptographic state records.
* **Schema Playground:** Dynamic frontend layout to construct tables, assign types, and add column constraints.
* **Real-Time Polling Engine:** Automated background polling loops ensuring instant UI synchronization across client states without manual browser reloads.
* **No-Cache Server Architecture:** Explicit server-side header evaluation rules applied to network responses to completely bypass browser caching blocks.

---

## Installation & Setup

### Prerequisites

* Python 3.10 or higher
* SQLite3 database engine core

### 1. Launch the Application Server

Open your terminal window and start the ASGI web process using the application module definition syntax:

```bash
python -m uvicorn app.main:app --reload --port 8000

```

Alternatively, running `main.py` directly inside PyCharm will spin up your development server loops automatically:

```bash
python backend/app/main.py

```

### 2. Access the Live Dashboard

Open your preferred web browser and direct it to the server routing address:

```
http://127.0.0.1:8000/

```

---

## API Endpoints Reference

| Endpoint | Method | Description |
| --- | --- | --- |
| `/inspect` | `GET` | Extracts the raw structural blueprint of all existing tables. |
| `/history` | `GET` | Compiles the timeline history of all verified schema commits. |
| `/create-table` | `POST` | Processes column arrays to execute physical database modifications. |
| `/commit` | `POST` | Freezes the active database structure into a version control node. |

