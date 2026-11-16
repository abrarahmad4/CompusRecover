# CampusRecover — Architecture & Design Document

## 1. System Vision
CampusRecover provides an authenticated, verified lost-and-found portal for college campuses. It replaces chaotic campus social media posts with a structured repository where items are registered, matched, verified, and claimed securely.

---

## 2. Architectural Layers

### A. Frontend Layer (`frontend/`)
- **Templates (`frontend/templates/`):** Jinja2 HTML templates inheriting from `base.html`.
- **Framework:** Bootstrap 5 (responsive grid, mobile-friendly navigation, modal dialogs).
- **Styles (`frontend/static/css/style.css`):** Custom university color schemes, badge components, and clean card styling.
- **Client Scripting (`frontend/static/js/main.js`):** Client-side form helpers, auto-dismissing notifications, and future asynchronous search filters.

### B. Application / Controller Layer (`backend/`)
- **Factory Pattern (`backend/__init__.py`):** Uses `create_app()` so configuration and testing environments can be spun up cleanly.
- **Route Blueprints (`backend/routes/`):**
  - `main_routes.py`: Landing, about, and informational routes.
  - `auth_routes.py`: Login, registration, and student ID verification.
  - `item_routes.py`: Lost and found item submission, directory search, and claim workflows.

### C. Data & Model Layer (`backend/models/`, `database/`)
- **ORM (Object-Relational Mapping):** Flask-SQLAlchemy decouples SQL dialect differences.
- **Local Dev:** SQLite file stored in `database/campus_recover.db`.
- **Production Path:** Standard connection string change to Azure Database for PostgreSQL (`psycopg2`).

### D. Cloud Media Storage (`azure/`)
- **Azure Blob Storage:** Prepared module (`azure/blob_storage.py`) to store uploaded item photographs securely in Microsoft Azure instead of filling up the application server's local disk.

---

## 3. Directory Layout Summary
- `backend/` -> Core Python Flask server and business logic.
- `frontend/` -> Jinja2 templates and browser static files (CSS/JS/images).
- `database/` -> Local SQLite database files & future schema migrations.
- `azure/` -> Cloud storage integration adapter.
- `docs/` -> Developer guides and project reports.
- `tests/` -> Pytest test suites.
